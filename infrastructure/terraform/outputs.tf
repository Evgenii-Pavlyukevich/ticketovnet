# Output the VM's public IP address
output "vm_external_ip" {
  description = "External IP address of the WB Video Cutter VM"
  value       = yandex_compute_instance.wb_video_cutter_vm.network_interface[0].nat_ip_address
}

# Output the VM's internal IP address
output "vm_internal_ip" {
  description = "Internal IP address of the WB Video Cutter VM"
  value       = yandex_compute_instance.wb_video_cutter_vm.network_interface[0].ip_address
}

# Output SSH connection command
output "ssh_connection_command" {
  description = "SSH command to connect to the VM"
  value       = "ssh -i ssh_key ubuntu@${yandex_compute_instance.wb_video_cutter_vm.network_interface[0].nat_ip_address}"
}

# Output SSH private key (save this securely)
output "ssh_private_key" {
  description = "SSH private key for connecting to the VM"
  value       = tls_private_key.vm_ssh_key.private_key_pem
  sensitive   = true
}

# Output Object Storage configuration
output "object_storage_bucket" {
  description = "Object Storage bucket name"
  value       = yandex_storage_bucket.wb_video_cutter_bucket.bucket
}

output "object_storage_access_key" {
  description = "Object Storage access key"
  value       = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.access_key
  sensitive   = true
}

output "object_storage_secret_key" {
  description = "Object Storage secret key"
  value       = yandex_iam_service_account_static_access_key.wb_video_cutter_static_key.secret_key
  sensitive   = true
}

# Output application URLs
output "application_url" {
  description = "Application URL"
  value       = var.domain_name != "" ? "https://${var.domain_name}" : "http://${yandex_compute_instance.wb_video_cutter_vm.network_interface[0].nat_ip_address}"
}

output "api_docs_url" {
  description = "API documentation URL"
  value       = var.domain_name != "" ? "https://${var.domain_name}/api/docs" : "http://${yandex_compute_instance.wb_video_cutter_vm.network_interface[0].nat_ip_address}/api/docs"
}

# Output database connection info
output "database_host" {
  description = "Database host (internal IP)"
  value       = yandex_compute_instance.wb_video_cutter_vm.network_interface[0].ip_address
}

output "generated_db_password" {
  description = "Generated database password"
  value       = random_password.db_password.result
  sensitive   = true
}