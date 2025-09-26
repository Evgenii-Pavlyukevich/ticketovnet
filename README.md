# ТикетовНЕТ (WB Video Cutter)

🎥 **Automated video extraction service for Wildberries pickup point managers from ipeye.ru surveillance systems.**

[![Production Status](https://img.shields.io/badge/Production-Live-brightgreen)](https://тикетовнет.рф)
[![Backend API](https://img.shields.io/badge/API-Operational-blue)](https://тикетовнет.рф/docs)
[![Architecture](https://img.shields.io/badge/Architecture-Microservices-orange)]()

## 🌟 Features

### ✅ **FULLY OPERATIONAL**
- **🤖 AI-Powered Event Extraction**: Uses YandexGPT to automatically identify events from text or images
- **📷 Advanced OCR Support**: Multi-image processing with Yandex Vision OCR and Tesseract fallback
- **🧠 Intelligent Event Pairing**: Automatically pairs client service interactions (e.g., "На примерку" → "Отказ клиента")
- **🌐 Browser Automation**: Headless Playwright automation for ipeye.ru video downloads
- **📁 Smart Folder Organization**: Request-based folder structure in Yandex Disk ("Товар 1", "Товар 2", etc.)
- **📹 Multi-Camera Support**: Configure multiple ipeye.ru cameras with shared access
- **⚡ Real-time Processing**: Celery-based distributed background task processing
- **🔐 OAuth Integration**: Secure Yandex Disk integration with token management
- **📱 Multi-step UI**: Intuitive event extraction → selection → processing workflow
- **🔒 SSL/HTTPS**: Full encryption with Let's Encrypt certificates
- **📊 Progress Tracking**: Real-time status updates and error handling

### 🚀 **Enhanced Features (Phase 11)**
- **Client Service Event Pairing**: Intelligent pairing of "Работа с клиентом" interactions
- **Request-based Folder Structure**: Automatic "Товар N" folder creation with auto-increment
- **Multi-Screenshot OCR**: Process multiple images simultaneously
- **Event Categorization**: AI distinguishes between client service and general events

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│           Production Stack              │
│       (Yandex Cloud Infrastructure)     │
│                                         │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │   Nginx     │  │  React Frontend │   │
│  │ (SSL/HTTPS) │──│   (Static)      │   │
│  └─────────────┘  └─────────────────┘   │
│          │                              │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │   FastAPI   │  │  Celery Worker  │   │
│  │  (Backend)  │──│  (Automation)   │   │
│  └─────────────┘  └─────────────────┘   │
│          │                │             │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │ PostgreSQL  │  │     Redis       │   │
│  │ (Database)  │  │  (Message Broker│   │
│  └─────────────┘  └─────────────────┘   │
└─────────────────────────────────────────┘
```

### Backend Stack
- **FastAPI**: High-performance async API framework with automatic OpenAPI docs
- **SQLAlchemy**: ORM with PostgreSQL for robust data persistence
- **Celery**: Distributed task queue for video processing workflows
- **Playwright**: Browser automation for ipeye.ru integration
- **YandexGPT**: AI-powered natural language event extraction
- **Yandex Vision OCR**: Cloud-based image text recognition
- **Alembic**: Database migration management

### Frontend Stack
- **React 18**: Modern component-based UI framework
- **TypeScript**: Type-safe JavaScript development
- **Vite**: Lightning-fast build tool and dev server
- **JWT Authentication**: Secure token-based authentication

### Infrastructure
- **Docker**: Complete containerization with multi-stage builds
- **Nginx**: Production reverse proxy with SSL termination
- **PostgreSQL**: ACID-compliant relational database
- **Redis**: High-performance in-memory data store for Celery
- **Yandex Cloud**: Enterprise-grade cloud hosting
- **Let's Encrypt**: Automated SSL certificate management

## 🚀 Quick Start

### Prerequisites
- Docker 20.10+ and Docker Compose 2.0+
- Node.js 18+ (for frontend development)
- Python 3.11+ (for backend development)

### Development Setup

1. **Clone the repository**
```bash
git clone https://github.com/Evgenii-Pavlyukevich/ticketovnet.git
cd ticketovnet
```

2. **Setup environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration (see Configuration section)
```

3. **Start the development environment**
```bash
docker-compose up -d
```

4. **Run database migrations**
```bash
docker exec tikectovnet_web_1 alembic upgrade head
```

5. **Access the application**
- 🌐 Frontend: http://localhost:3000
- 📡 Backend API: http://localhost:8000
- 📚 API Documentation: http://localhost:8000/docs
- 🗄️ Database Admin: http://localhost:5050 (PgAdmin)

## 📁 Project Structure

```
tikectovnet/
├── 📁 backend/                    # FastAPI backend application
│   ├── 📁 app/
│   │   ├── 📁 api/endpoints/      # REST API routes
│   │   ├── 📁 core/              # Core configuration & security
│   │   ├── 📁 models/            # SQLAlchemy database models
│   │   ├── 📁 services/          # Business logic services
│   │   │   ├── yandex_gpt.py     # AI event extraction
│   │   │   ├── yandex_ocr.py     # Cloud OCR service
│   │   │   ├── ipeye_automation.py # Browser automation
│   │   │   ├── yandex_disk.py    # Cloud storage integration
│   │   │   └── event_pairing.py  # Client service event pairing
│   │   └── 📁 workers/           # Celery background tasks
│   ├── 📁 alembic/               # Database migrations
│   └── 🐳 Dockerfile            # Backend container configuration
├── 📁 frontend/                  # React frontend application
│   ├── 📁 src/
│   │   ├── 📁 components/        # Reusable React components
│   │   ├── 📁 pages/            # Page-level components
│   │   │   ├── CreateTaskPage.tsx # Multi-step task creation
│   │   │   ├── TasksPage.tsx     # Task management
│   │   │   └── LoginPage.tsx     # Authentication
│   │   ├── 📁 services/         # API integration layer
│   │   └── 📁 config/           # Configuration management
│   └── 📁 dist/                 # Production build output
├── 📁 infrastructure/            # Infrastructure as Code
│   ├── 📁 terraform/            # Yandex Cloud resources
│   └── 📁 docker/              # Production configurations
│       └── nginx.conf           # Nginx reverse proxy config
├── 📄 docker-compose.yml        # Local development stack
├── 📄 TempProgresCompact.md     # Comprehensive project history
└── 📄 README.md                # This documentation
```

## 🔧 Configuration

### Core Environment Variables

```bash
# Database Configuration
DB_NAME=wb_video_cutter
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_HOST=db
DB_PORT=5432

# YandexGPT API (AI Event Extraction)
YANDEX_GPT_API_KEY=your_yandex_gpt_api_key
YANDEX_GPT_FOLDER_ID=your_yandex_folder_id
YANDEX_GPT_MODEL=yandexgpt-lite

# Yandex Disk OAuth (Cloud Storage)
YANDEX_DISK_CLIENT_ID=your_yandex_oauth_client_id
YANDEX_DISK_CLIENT_SECRET=your_yandex_oauth_secret
YANDEX_DISK_REDIRECT_URI=https://yourdomain.com/api/yandex-disk/auth/callback

# ipeye.ru Integration (Video Source)
IPEYE_LOGIN=your_ipeye_email@example.com
IPEYE_PASSWORD=your_ipeye_password

# Security & Authentication
SECRET_KEY=your_jwt_secret_key_256_bits
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_MINUTES=10080

# Production URLs
FRONTEND_URL=https://yourdomain.com
BACKEND_URL=https://yourdomain.com
```

## 🎯 Usage Workflow

### 1. **User Onboarding**
- 👤 Register account with email/password
- 🔐 Configure ipeye.ru shared camera access
- ☁️ Connect Yandex Disk via secure OAuth flow

### 2. **Video Processing Pipeline**
- 📸 **Input**: Upload image(s) or paste text with timestamps
- 🤖 **AI Extraction**: YandexGPT automatically identifies events
- 🎯 **Smart Selection**: Choose events for video processing
- ⚡ **Automation**: Browser downloads videos from ipeye.ru  
- 📁 **Organization**: Upload to structured Yandex Disk folders
- 📊 **Monitoring**: Real-time progress tracking

### 3. **Event Processing Types**

#### 📋 **General Events**
- Individual ±1 minute video clips
- Standard timestamp-based extraction
- Uploaded to main "Товар N" folder

#### 👥 **Client Service Events** *(Enhanced Feature)*
- 🧠 **Intelligent Pairing**: "На примерку" → "Отказ клиента"
- 📹 **Complete Interactions**: Full session videos (start-30s to end+30s)
- 📁 **Organized Storage**: Dedicated "Работа с клиентом" subfolders
- 🔗 **Visual Linking**: Frontend shows paired event relationships

## 📊 Database Schema

### Core Models
- **👤 Users**: Authentication, profiles, and camera configurations
- **📹 Cameras**: ipeye.ru camera access and settings  
- **📝 Tasks**: Main processing requests with comprehensive status tracking
- **⭐ Events**: AI-extracted events with categorization and pairing
- **🔄 Subtasks**: Individual video processing jobs with error handling
- **🔑 YandexDiskTokens**: Secure OAuth token storage with refresh logic

### Enhanced Schema (Phase 11)
- **Event Categorization**: `client_service` vs `general` event types
- **Event Pairing**: Foreign key relationships for interaction sessions
- **Folder Structure**: Request counters for auto-incrementing "Товар N" folders

## 🔄 Processing Pipeline Deep Dive

```mermaid
flowchart TD
    A[📱 User Input] --> B{📸 Type?}
    B -->|Image| C[🔍 Yandex OCR]
    B -->|Text| D[📝 Direct Processing]
    C --> E[🤖 YandexGPT Analysis]
    D --> E
    E --> F[📊 Event Categorization]
    F --> G[🔗 Intelligent Pairing]
    G --> H[✅ User Selection]
    H --> I[🌐 Browser Automation]
    I --> J[📹 Video Download]
    J --> K[☁️ Yandex Disk Upload]
    K --> L[✅ Completion]
```

### Processing Phases

1. **📥 Input Processing**: Multi-format input handling (text/images)
2. **🔍 OCR Extraction**: Cloud-based text recognition with fallback
3. **🤖 AI Analysis**: Natural language processing for event identification
4. **🧠 Smart Categorization**: Automatic event type classification
5. **🔗 Event Pairing**: Intelligent client service interaction matching
6. **🎯 User Selection**: Interactive event confirmation interface
7. **🌐 Browser Automation**: Headless ipeye.ru video extraction
8. **☁️ Cloud Organization**: Structured Yandex Disk folder management
9. **📊 Status Updates**: Real-time progress and error reporting

## 🏭 Production Deployment

### Current Production Environment
- **🌐 Domain**: https://тикетовнет.рф (Unicode) / https://xn--b1afbjkuf2ade.xn--p1ai (Punycode)
- **☁️ Infrastructure**: Yandex Cloud VM (4 vCPU, 8GB RAM)
- **🔒 SSL**: Let's Encrypt with automatic renewal
- **📡 API**: https://тикетовнет.рф/docs

### Deployment Process

```bash
# 1. Infrastructure provisioning (Terraform)
cd infrastructure/terraform
terraform init && terraform apply

# 2. Application deployment
scp -i ssh_key -r . ubuntu@server-ip:/opt/wb-video-cutter/
ssh -i ssh_key ubuntu@server-ip

# 3. Container orchestration
cd /opt/wb-video-cutter
docker-compose up -d

# 4. Database initialization
docker exec wb-video-cutter_web_1 alembic upgrade head
```

### SSL Setup (Automated)
```bash
sudo certbot --nginx -d тикетовнет.рф -d www.тикетовнет.рф
sudo systemctl enable certbot.timer
```

## 🧪 Development & Testing

### Backend Development
```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

### Frontend Development  
```bash
cd frontend
npm install
npm run dev
npm test
```

### Container Health Monitoring
```bash
# Service status
docker-compose ps

# Live logs
docker-compose logs -f web worker

# Resource usage
docker stats
```

## 📈 System Monitoring

### Key Metrics
- **📊 Task Processing Rate**: Events processed per minute
- **⏱️ Video Download Success Rate**: ipeye.ru automation reliability  
- **☁️ Upload Success Rate**: Yandex Disk integration health
- **🔄 Queue Length**: Celery task backlog monitoring
- **💾 Storage Usage**: Database and file system capacity

### Logging & Debugging
- **FastAPI Logs**: Request/response debugging
- **Celery Logs**: Task execution monitoring  
- **Nginx Logs**: Traffic analysis and SSL health
- **Database Logs**: Query performance and errors

## 🛠️ Troubleshooting

### Common Issues

#### 🚫 "События не найдены в тексте или изображении"
- **Cause**: OCR extraction failure or YandexGPT processing error
- **Solution**: Check API keys, verify image quality, review worker logs

#### ❌ Browser Automation Failures
- **Cause**: ipeye.ru interface changes or network issues
- **Solution**: Update selectors in `config/selectors.json`, verify credentials

#### 🔐 Yandex Disk Upload Errors  
- **Cause**: OAuth token expiration or API limits
- **Solution**: Refresh tokens, check Yandex API quotas

## 📚 Project Evolution History

This project has undergone 12 major development phases documented in `TempProgresCompact.md`:

- **Phase 1-3**: Foundation & Core Features ✅
- **Phase 4-6**: Production Deployment & SSL ✅  
- **Phase 7-9**: OAuth Integration & Bug Fixes ✅
- **Phase 10**: Browser Automation Perfection ✅
- **Phase 11**: Enhanced Client Service Events ✅
- **Phase 12**: Frontend Integration Completion ✅

## 🤝 Contributing

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Development Guidelines
- Follow existing code style and patterns
- Add tests for new features
- Update documentation for API changes
- Use conventional commit messages

## 📄 License

This project is proprietary software developed for Wildberries pickup point management.

**All Rights Reserved** - Unauthorized copying, modification, or distribution is prohibited.

## 🙏 Acknowledgments

- **🤖 YandexGPT**: Advanced AI event extraction capabilities
- **👁️ Yandex Vision OCR**: Cloud-based image text recognition  
- **📹 ipeye.ru**: Surveillance system integration platform
- **📦 Wildberries**: Business context and operational requirements
- **🏗️ Yandex Cloud**: Enterprise infrastructure and services

## 📞 Support & Contact

- **🐛 Bug Reports**: Create an issue on GitHub
- **💡 Feature Requests**: Open a discussion thread
- **📧 Direct Contact**: [evgenii.pavlyukevich@example.com]
- **📖 Documentation**: See `TempProgresCompact.md` for detailed implementation history

---

**🎯 Built with precision for Wildberries pickup point managers**

*Transforming manual video extraction into intelligent, automated workflow management*