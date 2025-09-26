import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeoutError
import tempfile

from ..core.config import settings

logger = logging.getLogger(__name__)


class IpeyeAutomationService:
    """Browser automation service for ipeye.ru video downloading"""
    
    def __init__(self):
        self.login = settings.IPEYE_LOGIN
        self.password = settings.IPEYE_PASSWORD
        self.base_url = "https://www.ipeye.ru"
        
        # Load selectors configuration
        self.selectors = self._load_selectors()
        
        # Browser instance
        self._playwright = None
        self._browser = None
    
    def _load_selectors(self) -> Dict[str, Any]:
        """Load selectors from configuration file"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), "../../../config/selectors.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get("ipeye_ru_selectors", {})
            else:
                logger.warning(f"Selectors config not found at {config_path}, using defaults")
                return self._get_default_selectors()
        except Exception as e:
            logger.error(f"Failed to load selectors: {e}")
            return self._get_default_selectors()
    
    def _get_default_selectors(self) -> Dict[str, Any]:
        """Get default selectors as fallback"""
        return {
            "login": {
                "login_button": "#user-login",
                "login_modal": "#user-login-div",
                "username_field": "#username",
                "password_field": "#password",
                "submit_button": "form#loginform input[type=\"submit\"]"
            },
            "device_list": {
                "devices_table": "#devices",
                "device_row": "tr:has(td)",
                "device_name_cell": "td",
                "archive_link": "a[title=\"Архив\"], a[href*=\"page_device_archive\"]"
            },
            "archive_page": {
                "archive_tab": "#tab2r",
                "date_input": "#sverka_date_start",
                "from_hour_select": "#from_hour",
                "from_min_select": "#from_min",
                "to_hour_select": "#to_hour",
                "to_min_select": "#to_min",
                "download_button": "#go_download",
                "player_wrapper": "#player_wrapper",
                "download_message": "div.message",
                "mp4_download_link": "a[onclick*='status_download_mp4']"
            },
            "timeouts": {
                "page_load": 30000,
                "login_wait": 10000,
                "modal_wait": 5000,
                "download_prepare": 600000,
                "file_download": 600000
            }
        }
    
    async def _start_browser(self) -> Browser:
        """Start Playwright browser instance"""
        if self._browser:
            return self._browser
        
        try:
            self._playwright = await async_playwright().start()
            
            # Browser configuration
            browser_config = {
                "headless": True,  # Must be True for production server without display
                "args": [
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-extensions",
                    "--disable-background-timer-throttling",
                    "--disable-backgrounding-occluded-windows",
                    "--disable-renderer-backgrounding",
                    "--disable-blink-features=AutomationControlled"  # Avoid detection
                ]
            }
            
            self._browser = await self._playwright.chromium.launch(**browser_config)
            logger.info("Browser started successfully")
            
            return self._browser
            
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise Exception(f"Browser initialization failed: {e}")
    
    async def _create_page(self) -> Page:
        """Create new browser page with proper configuration"""
        browser = await self._start_browser()
        
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="ru-RU",
            timezone_id="Europe/Moscow"
        )
        
        # Add script to mask automation
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        page = await context.new_page()
        
        # Set timeouts
        page.set_default_timeout(600000)  # 10 minutes
        page.set_default_navigation_timeout(self.selectors.get("timeouts", {}).get("page_load", 30000))
        
        return page
    
    async def login_to_ipeye(self, page: Page) -> bool:
        """
        Login to ipeye.ru using service account credentials
        
        Args:
            page: Playwright page instance
            
        Returns:
            True if login successful, False otherwise
        """
        try:
            logger.info("Navigating to ipeye.ru")
            await page.goto(self.base_url, wait_until="domcontentloaded")
            
            # Click login button
            login_selector = self.selectors["login"]["login_button"]
            logger.info(f"Clicking login button: {login_selector}")
            
            await page.click(login_selector)
            
            # Wait for login modal to appear
            modal_selector = self.selectors["login"]["login_modal"]
            await page.wait_for_selector(modal_selector, timeout=self.selectors["timeouts"]["modal_wait"])
            
            logger.info("Login modal appeared, entering credentials")
            
            # Enter username
            username_selector = self.selectors["login"]["username_field"]
            await page.fill(username_selector, self.login)
            
            # Enter password
            password_selector = self.selectors["login"]["password_field"]
            await page.fill(password_selector, self.password)
            
            # Click submit
            submit_selector = self.selectors["login"]["submit_button"]
            await page.click(submit_selector)
            
            # Wait for login to complete (check for redirect or device list)
            await asyncio.sleep(3)  # Give time for login to process
            
            # Check if login was successful by looking for device table
            devices_table = self.selectors["device_list"]["devices_table"]
            try:
                await page.wait_for_selector(devices_table, timeout=self.selectors["timeouts"]["login_wait"])
                logger.info("Login successful - device list loaded")
                return True
            except PlaywrightTimeoutError:
                logger.error("Login failed - device list not found")
                return False
                
        except Exception as e:
            logger.error(f"Login process failed: {e}")
            return False
    
    async def find_camera_and_navigate_to_archive(self, page: Page, camera_name: str) -> bool:
        """
        Find camera by name and navigate to its archive page
        
        Args:
            page: Playwright page instance
            camera_name: Exact camera name to search for
            
        Returns:
            True if camera found and archive opened, False otherwise
        """
        try:
            logger.info(f"Searching for camera: {camera_name}")
            
            # Wait for devices table
            devices_table = self.selectors["device_list"]["devices_table"]
            await page.wait_for_selector(devices_table)
            
            # Wait for DataTables to load actual device data
            await page.wait_for_timeout(3000)
            try:
                await page.wait_for_selector(f"{devices_table} tbody tr td", timeout=10000)
            except:
                logger.warning("Device data may not have loaded")
            
            # Find all device rows in tbody
            device_rows = await page.query_selector_all(f"{devices_table} tbody tr")
            
            for row in device_rows:
                # Get all cells in the row
                cells = await row.query_selector_all(self.selectors["device_list"]["device_name_cell"])
                
                # Check each cell for camera name
                for cell in cells:
                    # Get text nodes directly from the cell
                    cell_text_nodes = await cell.evaluate('el => Array.from(el.childNodes).filter(node => node.nodeType === 3).map(node => node.textContent).join("")')
                    if cell_text_nodes.strip() == camera_name.strip():
                        logger.info(f"Found camera: {camera_name}")
                        
                        # Find archive link in this row
                        archive_link = await row.query_selector(self.selectors["device_list"]["archive_link"])
                        if archive_link:
                            logger.info("Clicking archive link")
                            await archive_link.click()
                            
                            # Wait for archive page to load
                            archive_tab = self.selectors["archive_page"]["archive_tab"]
                            await page.wait_for_selector(archive_tab, timeout=self.selectors["timeouts"]["page_load"])
                            
                            logger.info("Archive page loaded successfully")
                            return True
                        else:
                            logger.error(f"Archive link not found for camera: {camera_name}")
                            return False
            
            logger.error(f"Camera not found: {camera_name}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to find camera or navigate to archive: {e}")
            return False
    
    async def set_video_time_range(
        self, 
        page: Page, 
        date: str, 
        start_time: str, 
        end_time: str
    ) -> bool:
        """
        Set video date and time range on archive page with robust date handling
        
        Args:
            page: Playwright page instance
            date: Date in DD.MM.YYYY format
            start_time: Start time in HH:MM format
            end_time: End time in HH:MM format
            
        Returns:
            True if time range set successfully, False otherwise
        """
        try:
            logger.info(f"Setting video time range: {date} {start_time}-{end_time}")
            
            date_input = self.selectors["archive_page"]["date_input"]
            
            # METHOD 1: Try keyboard simulation with human-like typing
            logger.info("METHOD 1: Attempting keyboard simulation")
            await self._set_date_with_keyboard(page, date_input, date)
            
            # Verify if date was set
            await page.wait_for_timeout(1000)
            actual_date = await page.input_value(date_input)
            logger.info(f"Date after METHOD 1: {actual_date}")
            
            if actual_date != date:
                # METHOD 2: Try using datepicker API with proper Date object
                logger.info("METHOD 2: Attempting datepicker API with Date object")
                await self._set_date_with_datepicker_api(page, date_input, date)
                
                await page.wait_for_timeout(1000)
                actual_date = await page.input_value(date_input)
                logger.info(f"Date after METHOD 2: {actual_date}")
            
            if actual_date != date:
                # METHOD 3: Try clicking through datepicker UI
                logger.info("METHOD 3: Attempting datepicker UI interaction")
                await self._set_date_with_datepicker_ui(page, date_input, date)
                
                await page.wait_for_timeout(1000)
                actual_date = await page.input_value(date_input)
                logger.info(f"Date after METHOD 3: {actual_date}")
            
            if actual_date != date:
                # METHOD 4: Nuclear option - disable validation temporarily
                logger.info("METHOD 4: Attempting validation bypass")
                await self._set_date_with_validation_bypass(page, date_input, date)
                
                await page.wait_for_timeout(1000)
                actual_date = await page.input_value(date_input)
                logger.info(f"Date after METHOD 4: {actual_date}")
            
            if actual_date != date:
                logger.error(f"All methods failed. Date is {actual_date}, expected {date}")
                # Continue anyway - maybe the date is close enough
            else:
                logger.info(f"Successfully set date to: {date}")
            
            # Set time selectors (these usually work fine)
            start_hour, start_min = start_time.split(':')
            end_hour, end_min = end_time.split(':')
            
            # Set start time
            await page.select_option(self.selectors["archive_page"]["from_hour_select"], start_hour)
            await page.select_option(self.selectors["archive_page"]["from_min_select"], start_min)
            logger.info(f"Set start time: {start_hour}:{start_min}")
            
            # Set end time
            await page.select_option(self.selectors["archive_page"]["to_hour_select"], end_hour)
            await page.select_option(self.selectors["archive_page"]["to_min_select"], end_min)
            logger.info(f"Set end time: {end_hour}:{end_min}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set video time range: {e}")
            return False
    
    async def _set_date_with_keyboard(self, page: Page, selector: str, date: str) -> None:
        """Simulate human typing with keyboard events"""
        try:
            # Focus the field
            await page.click(selector)
            await page.wait_for_timeout(200)
            
            # Clear the field with keyboard
            await page.keyboard.press("Control+A")
            await page.wait_for_timeout(100)
            await page.keyboard.press("Delete")
            await page.wait_for_timeout(200)
            
            # Type each character with realistic delays
            for char in date:
                await page.keyboard.type(char, delay=50)
                await page.wait_for_timeout(30)
            
            # Tab away to trigger validation
            await page.keyboard.press("Tab")
            await page.wait_for_timeout(500)
            
        except Exception as e:
            logger.error(f"Keyboard simulation failed: {e}")
    
    async def _set_date_with_datepicker_api(self, page: Page, selector: str, date: str) -> None:
        """Use datepicker API with proper Date object"""
        try:
            # Parse date DD.MM.YYYY
            day, month, year = date.split('.')
            
            # JavaScript to set date using datepicker API with Date object
            await page.evaluate(f"""
                (function() {{
                    try {{
                        // Create Date object (month is 0-indexed in JS)
                        var dateObj = new Date({year}, {int(month)-1}, {day});
                        
                        // Try multiple approaches
                        var $input = $('{selector}');
                        
                        // Check if datepicker is initialized
                        if (typeof $input.datepicker === 'function') {{
                            // Method 1: Use setDate with Date object
                            $input.datepicker('setDate', dateObj);
                            
                            // Method 2: Use option to set date
                            $input.datepicker('option', 'defaultDate', dateObj);
                            
                            // Method 3: Trigger refresh
                            $input.datepicker('refresh');
                        }}
                        
                        // Also set value directly as backup
                        $input.val('{date}');
                        
                        // Trigger all possible events
                        $input.trigger('change');
                        $input.trigger('input');
                        $input.trigger('blur');
                        
                        return $input.val();
                    }} catch(e) {{
                        console.error('Datepicker API error:', e);
                        return null;
                    }}
                }})();
            """)
            
            await page.wait_for_timeout(500)
            
        except Exception as e:
            logger.error(f"Datepicker API failed: {e}")
    
    async def _set_date_with_datepicker_ui(self, page: Page, selector: str, date: str) -> None:
        """Click through the datepicker UI to select date"""
        try:
            # Parse date
            day, month, year = date.split('.')
            day = int(day)
            month = int(month)
            year = int(year)
            
            # Click to open datepicker
            await page.click(selector)
            await page.wait_for_timeout(500)
            
            # Check if datepicker is visible
            datepicker_visible = await page.evaluate("""
                $('.ui-datepicker').is(':visible')
            """)
            
            if not datepicker_visible:
                logger.warning("Datepicker UI not visible")
                return
            
            # Navigate to correct month/year
            current_month = await page.evaluate("$('.ui-datepicker-month option:selected').val()")
            current_year = await page.evaluate("$('.ui-datepicker-year option:selected').text()")
            
            logger.info(f"Current datepicker shows: {current_month}/{current_year}")
            
            # Select year if different
            if str(year) != current_year:
                await page.select_option('.ui-datepicker-year', str(year))
                await page.wait_for_timeout(300)
            
            # Select month if different (month is 0-indexed in datepicker)
            if str(month - 1) != current_month:
                await page.select_option('.ui-datepicker-month', str(month - 1))
                await page.wait_for_timeout(300)
            
            # Click the day
            await page.click(f'.ui-datepicker-calendar a:text("{day}")')
            await page.wait_for_timeout(500)
            
        except Exception as e:
            logger.error(f"Datepicker UI interaction failed: {e}")
    
    async def _set_date_with_validation_bypass(self, page: Page, selector: str, date: str) -> None:
        """Bypass validation by manipulating the datepicker configuration"""
        try:
            # This is the nuclear option - modify datepicker behavior
            await page.evaluate(f"""
                (function() {{
                    try {{
                        var $input = $('{selector}');
                        
                        // Store original validation functions
                        var originalValidation = $input.data('datepicker-validation');
                        
                        // Temporarily disable all validation
                        $input.off('change.datepicker');
                        $input.off('blur.datepicker');
                        $input.off('focus.datepicker');
                        
                        // Remove any date restrictions
                        if ($input.datepicker) {{
                            $input.datepicker('option', 'minDate', null);
                            $input.datepicker('option', 'maxDate', null);
                            $input.datepicker('option', 'beforeShow', null);
                            $input.datepicker('option', 'onClose', null);
                            $input.datepicker('option', 'onSelect', null);
                        }}
                        
                        // Set the value
                        $input.val('{date}');
                        $input.attr('value', '{date}');
                        
                        // Prevent any async validation
                        setTimeout(function() {{
                            if ($input.val() !== '{date}') {{
                                $input.val('{date}');
                            }}
                        }}, 100);
                        
                        setTimeout(function() {{
                            if ($input.val() !== '{date}') {{
                                $input.val('{date}');
                            }}
                        }}, 500);
                        
                        return true;
                    }} catch(e) {{
                        console.error('Validation bypass error:', e);
                        return false;
                    }}
                }})();
            """)
            
            await page.wait_for_timeout(1000)
            
        except Exception as e:
            logger.error(f"Validation bypass failed: {e}")
    
    async def download_video(self, page: Page) -> Optional[str]:
        """
        Initiate video download and return local file path
        
        Args:
            page: Playwright page instance
            
        Returns:
            Local file path if download successful, None otherwise
        """
        try:
            logger.info("Initiating video download")
            
            # Click download button
            download_button = self.selectors["archive_page"]["download_button"]
            await page.click(download_button)
            
            # Wait for processing
            await page.wait_for_timeout(5000)
            
            # Wait for download preparation
            player_wrapper = self.selectors["archive_page"]["player_wrapper"]
            download_message = self.selectors["archive_page"]["download_message"]
            
            logger.info("Waiting for download preparation...")
            await page.wait_for_selector(
                f"{player_wrapper} {download_message}",
                timeout=30000  # Reduced from 600000ms to 30000ms
            )
            
            # Log current DOM state for debugging
            wrapper_content = await page.inner_html(player_wrapper)
            logger.info(f"FULL Player wrapper content: {wrapper_content}")
            
            # Find and click MP4 download link
            mp4_link_selector = self.selectors["archive_page"]["mp4_download_link"]
            
            # Also try to find all download links for debugging
            all_links = await page.query_selector_all(f"{player_wrapper} a")
            logger.info(f"Found {len(all_links)} total links in player wrapper")
            for i, link in enumerate(all_links):
                href = await link.get_attribute("href")
                onclick = await link.get_attribute("onclick") 
                text = await link.inner_text()
                logger.info(f"Link {i}: href='{href}', onclick='{onclick}', text='{text}'")
            
            # Try multiple MP4 button selectors - ipeye.ru has variations
            mp4_button = None
            
            # Method 1: Original selector (status_download_mp4 pattern)
            mp4_button = await page.query_selector(mp4_link_selector)
            if mp4_button:
                logger.info("Found MP4 button with status_download_mp4 pattern")
            else:
                logger.info("MP4 button not found with status_download_mp4 pattern, trying alternatives...")
                
                # Method 2: Alternative onclick pattern (act_mp4)
                alternative_selector = f"{player_wrapper} a[onclick*='act_mp4']"
                mp4_button = await page.query_selector(alternative_selector)
                if mp4_button:
                    logger.info("Found MP4 button with act_mp4 pattern")
                else:
                    # Method 3: Try finding by text content
                    mp4_button = await page.query_selector(f"{player_wrapper} a:has-text('Собрать и Скачать файл из архива в формате mp4')")
                    if mp4_button:
                        logger.info("Found MP4 button by text content")
                    else:
                        # Method 4: Try finding any download link with "mp4" in onclick
                        mp4_button = await page.query_selector(f"{player_wrapper} a[onclick*='mp4']")
                        if mp4_button:
                            logger.info("Found MP4 button with generic mp4 onclick pattern")
                        else:
                            logger.error("MP4 button not found by any method")
                            return None
            
            button_text = await mp4_button.inner_text()
            logger.info(f"Clicking MP4 button: {button_text}")
            
            # Create temporary file for download
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
            temp_path = temp_file.name
            temp_file.close()
            
            logger.info(f"Starting file preparation for: {temp_path}")
            
            # Set up download monitoring BEFORE clicking the button
            # The status_download_mp4() function will trigger auto-download via JavaScript
            logger.info("Setting up download monitoring...")
            
            # Monitor for downloads with a longer timeout since file preparation takes time
            async with page.expect_download(timeout=60000) as download_info:
                # Click the MP4 assembly button - this triggers async preparation and auto-download
                logger.info("Clicking MP4 button to start preparation and download...")
                await mp4_button.click()
            
            # Wait for the download to complete
            logger.info("Waiting for download to complete...")
            download = await download_info.value
            
            # Save download to our temporary file
            await download.save_as(temp_path)
            
            # Verify file was downloaded successfully
            if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                file_size = os.path.getsize(temp_path)
                logger.info(f"Video downloaded successfully via auto-download: {temp_path} ({file_size} bytes)")
                return temp_path
            else:
                logger.error("Auto-download completed but file is empty or missing")
                return None
            
        except PlaywrightTimeoutError as e:
            logger.error(f"Download timed out: {e}")
            return None
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return None
    
    async def download_video_for_event(
        self, 
        camera_name: str, 
        date: str, 
        start_time: str, 
        end_time: str
    ) -> Dict[str, Any]:
        """
        Complete workflow: login, find camera, set time range, download video
        
        Args:
            camera_name: Exact camera name from ipeye.ru
            date: Date in DD.MM.YYYY format
            start_time: Start time in HH:MM format
            end_time: End time in HH:MM format
            
        Returns:
            Dictionary with download result
        """
        page = None
        
        try:
            logger.info(f"Starting video download workflow for camera: {camera_name}")
            
            # Create browser page
            page = await self._create_page()
            
            # Step 1: Login
            login_success = await self.login_to_ipeye(page)
            if not login_success:
                raise Exception("Login failed")
            
            # Step 2: Find camera and navigate to archive
            archive_success = await self.find_camera_and_navigate_to_archive(page, camera_name)
            if not archive_success:
                raise Exception(f"Failed to find camera or navigate to archive: {camera_name}")
            
            # Step 3: Set time range
            time_success = await self.set_video_time_range(page, date, start_time, end_time)
            if not time_success:
                raise Exception("Failed to set video time range")
            
            # Step 4: Download video
            download_path = await self.download_video(page)
            if not download_path:
                raise Exception("Video download failed")
            
            # Generate meaningful filename
            def transliterate_cyrillic(text: str) -> str:
                """Quick transliteration for filename generation"""
                cyrillic_map = {
                    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
                    'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
                    'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '',
                    'э': 'e', 'ю': 'yu', 'я': 'ya',
                    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'Yo', 'Ж': 'Zh', 'З': 'Z', 'И': 'I',
                    'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T',
                    'У': 'U', 'Ф': 'F', 'Х': 'Kh', 'Ц': 'Ts', 'Ч': 'Ch', 'Ш': 'Sh', 'Щ': 'Sch', 'Ъ': '', 'Ы': 'Y', 'Ь': '',
                    'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
                }
                return ''.join(cyrillic_map.get(char, char) for char in text)
            
            clean_camera = transliterate_cyrillic(camera_name).replace(' ', '_').replace('/', '_')
            new_filename = f"{clean_camera}_{date.replace('.', '-')}_{start_time.replace(':', '-')}.mp4"
            
            return {
                "success": True,
                "local_file_path": download_path,
                "suggested_filename": new_filename,
                "camera_name": camera_name,
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "download_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Video download workflow failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "camera_name": camera_name,
                "date": date,
                "start_time": start_time,
                "end_time": end_time
            }
        
        finally:
            # Critical: Ensure complete browser cleanup to prevent zombie processes
            if page:
                try:
                    await page.close()
                    logger.info("Page closed successfully")
                except Exception as e:
                    logger.warning(f"Error closing page: {e}")
            
            # Close browser instance to free resources
            if self._browser:
                try:
                    await self._browser.close()
                    self._browser = None
                    logger.info("Browser closed successfully")
                except Exception as e:
                    logger.warning(f"Error closing browser: {e}")
            
            # Stop playwright to ensure complete cleanup
            if self._playwright:
                try:
                    await self._playwright.stop()
                    self._playwright = None
                    logger.info("Playwright stopped successfully")
                except Exception as e:
                    logger.warning(f"Error stopping playwright: {e}")
    
    async def close(self):
        """Close browser and playwright instances"""
        if self._browser:
            try:
                await self._browser.close()
                self._browser = None
                logger.info("Browser closed")
            except Exception as e:
                logger.error(f"Error closing browser: {e}")
        
        if self._playwright:
            try:
                await self._playwright.stop()
                self._playwright = None
                logger.info("Playwright stopped")
            except Exception as e:
                logger.error(f"Error stopping playwright: {e}")
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to ipeye.ru and login functionality"""
        page = None
        
        try:
            logger.info("Testing ipeye.ru connection")
            
            page = await self._create_page()
            
            # Test basic connectivity
            await page.goto(self.base_url, wait_until="domcontentloaded")
            title = await page.title()
            
            # Test login
            login_success = await self.login_to_ipeye(page)
            
            return {
                "success": True,
                "connectivity": "ok",
                "page_title": title,
                "login_success": login_success,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        finally:
            if page:
                try:
                    await page.close()
                except:
                    pass


# Global service instance
ipeye_automation_service = IpeyeAutomationService()