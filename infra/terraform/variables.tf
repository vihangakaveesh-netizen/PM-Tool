variable "aws_region" {
  description = "AWS region for the reference deployment."
  type        = string
  default     = "ap-southeast-1"
}

variable "project_name" {
  description = "Name prefix applied to every resource."
  type        = string
  default     = "pm-tool"
}

variable "environment" {
  description = "Deployment environment label (for tags)."
  type        = string
  default     = "demo"
}

variable "vpc_cidr" {
  description = "CIDR block of the VPC."
  type        = string
  default     = "10.20.0.0/16"
}

variable "az_count" {
  description = "Number of Availability Zones to span (min 2 for the ALB)."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2 && var.az_count <= 3
    error_message = "az_count must be 2 or 3."
  }
}

variable "container_port" {
  description = "Port the FastAPI container listens on."
  type        = number
  default     = 8000
}

variable "health_check_path" {
  description = "ALB target group health check path."
  type        = string
  default     = "/api/health"
}

variable "image_tag" {
  description = "Image tag in ECR to deploy."
  type        = string
  default     = "latest"
}

variable "task_cpu" {
  description = "Fargate task CPU units."
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "Fargate task memory in MiB."
  type        = number
  default     = 512
}

variable "desired_count" {
  description = "Number of running Fargate tasks."
  type        = number
  default     = 1
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention in days."
  type        = number
  default     = 14
}

variable "secret_keys" {
  description = "Keys stored in the Secrets Manager JSON secret and injected as container env vars. Values are set out-of-band, never in Terraform."
  type        = list(string)
  default     = ["MONGODB_URI", "JWT_SECRET"]
}

variable "container_environment" {
  description = "Non-secret environment variables for the container."
  type        = map(string)
  default = {
    MONGODB_DB      = "pm_tool"
    COOKIE_SECURE   = "true"
    COOKIE_SAMESITE = "none"
    SEED_DEMO_DATA  = "true"
    CORS_ORIGINS    = "https://example.vercel.app"
  }
}
