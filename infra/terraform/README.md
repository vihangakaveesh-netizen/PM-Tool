# PM-Tool: AWS Terraform Reference Blueprint

AWS reference IaC (CLF-C02 study aligned) for the PM-Tool FastAPI backend. The **live demo runs at $0 on Render + Vercel + MongoDB Atlas M0**. This blueprint shows how the same container would run on AWS. It is not applied for the live demo.

## Architecture

```mermaid
flowchart LR
  U[User / Vercel SPA] -->|HTTP :80| ALB[Application Load Balancer]
  subgraph VPC[VPC 10.20.0.0/16]
    subgraph Public[Public subnets]
      ALB
      NAT[NAT Gateway]
    end
    subgraph Private[Private subnets]
      ECS[ECS Fargate service<br/>FastAPI :8000]
    end
  end
  ALB -->|/api/health + traffic| ECS
  ECR[(ECR)] -->|image pull| ECS
  SM[(Secrets Manager<br/>MONGODB_URI, JWT_SECRET)] -->|inject at start| ECS
  ECS -->|logs| CW[CloudWatch Logs]
  ECS -->|egress via NAT| NAT --> Atlas[(MongoDB Atlas)]
```

## Resources

| Service | Terraform resources |
|---|---|
| VPC | `aws_vpc`, public and private subnets, IGW, single NAT, route tables |
| ECR | `aws_ecr_repository`, lifecycle policy (keep 10 images), scan on push |
| ALB | `aws_lb`, target group (IP type, health check `/api/health`), HTTP listener |
| ECS Fargate | cluster (Container Insights), task definition, service in private subnets |
| Secrets Manager | `aws_secretsmanager_secret` (container only, value set out-of-band) |
| CloudWatch | log group `/ecs/pm-tool` with retention |
| IAM | task execution role (managed policy + `GetSecretValue` on one secret) |

## Usage

```bash
cd infra/terraform
terraform init
terraform fmt -check
terraform validate
terraform plan -var 'container_environment={MONGODB_DB="pm_tool",CORS_ORIGINS="https://your-app.vercel.app"}'
```

Applying creates billable resources (NAT gateway and ALB are not free tier). Run `terraform destroy` afterwards.

After `apply`, set the secret value (never put it in Terraform or Git):

```bash
aws secretsmanager put-secret-value \
  --secret-id pm-tool/app \
  --secret-string '{"MONGODB_URI":"<atlas-uri>","JWT_SECRET":"<random-string>"}'
```

Then push the image to the `ecr_repository_url` output and force a new deployment.

## Notes

- HTTP only on port 80. A production setup adds an ACM certificate and an HTTPS listener.
- One NAT gateway keeps cost down. Use one per AZ for high availability.
- No secrets are stored in this directory. State is local by default; use an S3 backend for team use.
