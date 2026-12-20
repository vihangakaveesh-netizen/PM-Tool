output "alb_dns_name" {
  description = "Public DNS name of the Application Load Balancer."
  value       = aws_lb.app.dns_name
}

output "ecr_repository_url" {
  description = "ECR repository URL to push the API image to."
  value       = aws_ecr_repository.app.repository_url
}

output "ecs_cluster_name" {
  description = "Name of the ECS cluster."
  value       = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  description = "Name of the ECS Fargate service."
  value       = aws_ecs_service.app.name
}

output "secret_arn" {
  description = "ARN of the Secrets Manager secret holding runtime secrets."
  value       = aws_secretsmanager_secret.app.arn
}

output "log_group_name" {
  description = "CloudWatch log group for the API containers."
  value       = aws_cloudwatch_log_group.app.name
}
