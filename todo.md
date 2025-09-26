Comprehensive Implementation Plan for WB Video Cutter                          │
     │                                                                                │
     │ Project Overview                                                               │
     │                                                                                │
     │ Build a web service that automatically cuts and uploads video fragments from   │
     │ ipeye.ru surveillance system based on user-provided timestamps, using AI for   │
     │ event recognition and browser automation for video extraction.                 │
     │                                                                                │
     │ Phase 1: Infrastructure Setup (Days 1-2)                                       │
     │                                                                                │
     │ 1. Docker Environment                                                          │
     │   - Create docker-compose.yml with services: web (FastAPI), worker (Celery), db│
     │  (PostgreSQL), redis, nginx                                                    │
     │   - Set up Dockerfile for Python backend with Playwright dependencies          │
     │   - Configure environment variables (.env) for sensitive data                  │
     │ 2. Database Schema                                                             │
     │   - Design PostgreSQL tables: users, cameras, tasks, subtasks, events          │
     │   - Implement user authentication and session management                       │
     │   - Create database migrations using Alembic                                   │
     │                                                                                │
     │ Phase 2: Backend Core (Days 3-5)                                               │
     │                                                                                │
     │ 1. FastAPI Application Structure                                               │
     │   - Set up project structure with routers for auth, tasks, users, cameras      │
     │   - Implement JWT-based authentication system                                  │
     │   - Create Pydantic models for request/response validation                     │
     │ 2. Celery Task Queue                                                           │
     │   - Configure Celery with Redis broker                                         │
     │   - Create task workers for video processing pipeline                          │
     │   - Implement task status tracking and error handling                          │
     │ 3. External API Integrations                                                   │
     │   - YandexGPT API client for event extraction from text/images                 │
     │   - Tesseract OCR integration for screenshot text extraction                   │
     │   - Yandex Disk OAuth implementation for file uploads                          │
     │                                                                                │
     │ Phase 3: Browser Automation Engine (Days 6-8)                                  │
     │                                                                                │
     │ 1. Playwright Automation                                                       │
     │   - Create ipeye.ru browser automation module with configurable selectors      │
     │   - Implement login, camera selection, archive navigation, and video download  │
     │ workflows                                                                      │
     │   - Add robust error handling and retry mechanisms                             │
     │ 2. Configuration Management                                                    │
     │   - Create selectors.json for easy DOM selector updates                        │
     │   - Implement logging and monitoring for automation steps                      │
     │   - Add timeout and failure recovery mechanisms                                │
     │                                                                                │
     │ Phase 4: Frontend Development (Days 9-12)                                      │
     │                                                                                │
     │ 1. React Application Setup                                                     │
     │   - Create React app with routing (registration, login, dashboard, tasks)      │
     │   - Implement responsive UI components using modern CSS frameworks             │
     │   - Set up state management (Context API or Redux)                             │
     │ 2. Key User Flows                                                              │
     │   - Multi-step task creation: text/image input → event recognition → selection │
     │ → processing                                                                   │
     │   - User onboarding with camera setup and Yandex Disk integration              │
     │   - Task monitoring dashboard with real-time status updates                    │
     │ 3. File Handling                                                               │
     │   - Image upload component for screenshots                                     │
     │   - Drag-and-drop interface for text input                                     │
     │   - Progress indicators and error state handling                               │
     │                                                                                │
     │ Phase 5: Integration & Testing (Days 13-15)                                    │
     │                                                                                │
     │ 1. API Integration                                                             │
     │   - Connect React frontend to FastAPI backend                                  │
     │   - Implement real-time updates using WebSockets or Server-Sent Events         │
     │   - Add comprehensive error handling and user feedback                         │
     │ 2. Testing                                                                     │
     │   - Unit tests for critical backend functions                                  │
     │   - Integration tests for API endpoints                                        │
     │   - End-to-end tests for complete user workflows                               │
     │   - Browser automation testing with mock scenarios                             │
     │                                                                                │
     │ Phase 6: Deployment Preparation (Days 16-17)                                   │
     │                                                                                │
     │ 1. Production Configuration                                                    │
     │   - Configure nginx for static file serving and API proxying                   │
     │   - Set up SSL certificates and security headers                               │
     │   - Optimize Docker images for production                                      │
     │ 2. Monitoring & Logging                                                        │
     │   - Implement structured logging across all services                           │
     │   - Set up health checks for all components                                    │
     │   - Add metrics collection for task processing                                 │
     │                                                                                │
     │ Phase 7: Yandex Cloud Deployment (Days 18-20)                                  │
     │                                                                                │
     │ 1. Terraform Infrastructure                                                    │
     │   - Create Terraform scripts for VM, networking, and Object Storage            │
     │   - Configure security groups and firewall rules                               │
     │   - Set up automated backup strategies                                         │
     │ 2. CI/CD Pipeline                                                              │
     │   - Implement deployment automation                                            │
     │   - Set up monitoring and alerting                                             │
     │   - Create rollback procedures                                                 │
     │                                                                                │
     │ Key Technical Decisions                                                        │
     │                                                                                │
     │ - Security: Environment-based credential management, OAuth for Yandex Disk     │
     │ - Scalability: Modular architecture ready for horizontal scaling               │
     │ - Reliability: Comprehensive error handling, retry mechanisms, and task        │
     │ persistence                                                                    │
     │ - Maintainability: Configuration-driven selectors, structured logging,         │
     │ comprehensive testing                                                          │
     │                                                                                │
     │ Risk Mitigation                                                                │
     │                                                                                │
     │ - ipeye.ru interface changes: Configurable selectors and robust element        │
     │ detection                                                                      │
     │ - API rate limits: Implement queuing and retry mechanisms                      │
     │ - File storage: Use Object Storage with automatic cleanup policies             │
     │ - User experience: Progressive enhancement and graceful degradation            │
     │                                                                                │
     │ This plan delivers an MVP in ~20 days while establishing architecture for      │
     │ future scaling to distributed systems with managed services. 