# Yandex Cloud configuration
variable "yc_token" {
  description = "Yandex Cloud OAuth token"
  type        = string
  sensitive   = true
}

variable "cloud_id" {
  description = "Yandex Cloud ID"
  type        = string
}

variable "folder_id" {
  description = "Yandex Cloud Folder ID"
  type        = string
}

variable "yc_zone" {
  description = "Yandex Cloud zone"
  type        = string
  default     = "ru-central1-a"
}

# Application configuration
variable "yandex_gpt_api_key" {
  description = "YandexGPT API key"
  type        = string
  sensitive   = true
}

variable "yandex_disk_client_id" {
  description = "Yandex Disk OAuth client ID"
  type        = string
  sensitive   = true
}

variable "yandex_disk_client_secret" {
  description = "Yandex Disk OAuth client secret"
  type        = string
  sensitive   = true
}

# Security configuration
variable "admin_cidr_blocks" {
  description = "CIDR blocks allowed to access SSH (admin IPs)"
  type        = list(string)
  default     = ["0.0.0.0/0"] # Change this to your IP for production
}

# Optional DNS configuration
variable "domain_name" {
  description = "Domain name for the application (optional)"
  type        = string
  default     = ""
}

# Environment configuration
variable "environment" {
  description = "Environment name (prod, staging, dev)"
  type        = string
  default     = "prod"
}