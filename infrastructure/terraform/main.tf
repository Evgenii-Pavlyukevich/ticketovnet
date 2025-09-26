terraform {
  required_version = ">= 0.13"
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = ">= 0.61.0"
    }
  }
}

# Configure the Yandex Cloud Provider
provider "yandex" {
  token     = var.yc_token
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
  zone      = var.yc_zone
}

# Use existing default VPC Network
data "yandex_vpc_network" "wb_video_cutter_network" {
  network_id = "enpdil753vv2smmi4m12"
}

# Create subnet for the application
resource "yandex_vpc_subnet" "wb_video_cutter_subnet" {
  name           = "wb-video-cutter-subnet"
  description    = "Subnet for WB Video Cutter application"
  v4_cidr_blocks = ["10.2.0.0/16"]
  zone           = var.yc_zone
  network_id     = data.yandex_vpc_network.wb_video_cutter_network.id
}

# Security group for the application
resource "yandex_vpc_security_group" "wb_video_cutter_sg" {
  name        = "wb-video-cutter-sg"
  description = "Security group for WB Video Cutter"
  network_id  = data.yandex_vpc_network.wb_video_cutter_network.id

  # Allow incoming HTTP traffic
  ingress {
    protocol       = "TCP"
    description    = "HTTP"
    v4_cidr_blocks = ["0.0.0.0/0"]
    port           = 80
  }

  # Allow incoming HTTPS traffic
  ingress {
    protocol       = "TCP"
    description    = "HTTPS"
    v4_cidr_blocks = ["0.0.0.0/0"]
    port           = 443
  }

  # Allow SSH access for administration
  ingress {
    protocol       = "TCP"
    description    = "SSH"
    v4_cidr_blocks = var.admin_cidr_blocks
    port           = 22
  }

  # Allow all outgoing traffic
  egress {
    protocol       = "ANY"
    description    = "All outgoing traffic"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

# Service account for the VM
resource "yandex_iam_service_account" "wb_video_cutter_sa" {
  name        = "wb-video-cutter-sa"
  description = "Service account for WB Video Cutter VM"
}

# Assign roles to service account
resource "yandex_resourcemanager_folder_iam_member" "sa_storage_admin" {
  folder_id = var.folder_id
  role      = "storage.admin"
  member    = "serviceAccount:${yandex_iam_service_account.wb_video_cutter_sa.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "sa_compute_admin" {
  folder_id = var.folder_id
  role      = "compute.admin"
  member    = "serviceAccount:${yandex_iam_service_account.wb_video_cutter_sa.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "sa_vision_user" {
  folder_id = var.folder_id
  role      = "ai.vision.user"
  member    = "serviceAccount:${yandex_iam_service_account.wb_video_cutter_sa.id}"
}

# Create static access key for Object Storage
resource "yandex_iam_service_account_static_access_key" "wb_video_cutter_static_key" {
  service_account_id = yandex_iam_service_account.wb_video_cutter_sa.id
  description        = "Static access key for Object Storage"
}

# Create Object Storage bucket
resource "yandex_storage_bucket" "wb_video_cutter_bucket" {
  bucket = "wb-video-cutter-${random_string.bucket_suffix.result}"
  
  access_key = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.access_key
  secret_key = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.secret_key

  lifecycle_rule {
    id      = "cleanup_old_files"
    enabled = true

    expiration {
      days = 7
    }

    noncurrent_version_expiration {
      days = 3
    }
  }
}

# Random string for unique bucket name
resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}

# Generate SSH key pair for VM access
resource "tls_private_key" "vm_ssh_key" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

# Create Compute Instance
resource "yandex_compute_instance" "wb_video_cutter_vm" {
  name        = "wb-video-cutter-vm"
  hostname    = "wb-video-cutter"
  description = "VM for WB Video Cutter application"
  platform_id = "standard-v3"
  zone        = var.yc_zone

  # VM specifications - minimum requirements (2 vCPU, 4GB RAM)
  resources {
    cores         = 2
    memory        = 4
    core_fraction = 100
  }

  # Boot disk - minimum storage
  boot_disk {
    initialize_params {
      image_id = "fd8kdq6d0p8sij7h5qe3" # Ubuntu 22.04 LTS
      size     = 20 # GB - minimum storage
      type     = "network-ssd"
    }
  }

  # Network interface
  network_interface {
    subnet_id          = yandex_vpc_subnet.wb_video_cutter_subnet.id
    nat                = true
    security_group_ids = [yandex_vpc_security_group.wb_video_cutter_sg.id]
  }

  # Service account
  service_account_id = yandex_iam_service_account.wb_video_cutter_sa.id

  # SSH access
  metadata = {
    ssh-keys = "ubuntu:${tls_private_key.vm_ssh_key.public_key_openssh}"
    user-data = templatefile("${path.module}/cloud-init.yaml", {
      docker_compose_content = base64encode(file("${path.module}/../../docker-compose.yml"))
      env_content = base64encode(templatefile("${path.module}/production.env", {
        db_password = random_password.db_password.result
        secret_key = random_password.secret_key.result
        object_storage_access_key = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.access_key
        object_storage_secret_key = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.secret_key
        object_storage_bucket = yandex_storage_bucket.wb_video_cutter_bucket.bucket
        yandex_gpt_api_key = var.yandex_gpt_api_key
        yandex_gpt_folder_id = var.folder_id
        yandex_disk_client_id = var.yandex_disk_client_id
        yandex_disk_client_secret = var.yandex_disk_client_secret
      }))
    })
  }

  # Allow stopping for maintenance
  allow_stopping_for_update = true
}

# Generate secure passwords
resource "random_password" "db_password" {
  length  = 32
  special = true
}

resource "random_password" "secret_key" {
  length  = 64
  special = true
}

# Create DNS record (optional)
resource "yandex_dns_zone" "wb_video_cutter_zone" {
  count = var.domain_name != "" ? 1 : 0
  
  name   = "wb-video-cutter-zone"
  zone   = "${var.domain_name}."
  public = true
}

resource "yandex_dns_recordset" "wb_video_cutter_a_record" {
  count = var.domain_name != "" ? 1 : 0
  
  zone_id = yandex_dns_zone.wb_video_cutter_zone[0].id
  name    = var.domain_name
  type    = "A"
  ttl     = 300
  data    = [yandex_compute_instance.wb_video_cutter_vm.network_interface[0].nat_ip_address]
}