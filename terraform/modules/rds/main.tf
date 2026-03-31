########################################
# RDS Module — PostgreSQL Multi-AZ
########################################

variable "project_name" { type = string }
variable "environment" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet_ids" { type = list(string) }
variable "instance_class" { type = string; default = "db.t3.medium" }
variable "allocated_storage" { type = number; default = 50 }
variable "engine_version" { type = string; default = "15.4" }

locals {
  db_name = "${var.project_name}-${var.environment}-db"
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

resource "aws_db_subnet_group" "main" {
  name       = "${local.db_name}-subnet-group"
  subnet_ids = var.private_subnet_ids
  tags       = merge(local.common_tags, { Name = "${local.db_name}-subnet-group" })
}

resource "aws_security_group" "db" {
  name_prefix = "${local.db_name}-"
  vpc_id      = var.vpc_id

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }

  tags = merge(local.common_tags, { Name = "${local.db_name}-sg" })
}

resource "aws_db_instance" "main" {
  identifier     = local.db_name
  engine         = "postgres"
  engine_version = var.engine_version
  instance_class = var.instance_class

  allocated_storage     = var.allocated_storage
  max_allocated_storage = var.allocated_storage * 2
  storage_encrypted     = true

  db_name  = replace(var.project_name, "-", "_")
  username = "sre_admin"
  password = "CHANGE_ME_USE_SECRETS_MANAGER"

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.db.id]

  multi_az                = var.environment == "prod" ? true : false
  backup_retention_period = var.environment == "prod" ? 7 : 1
  deletion_protection     = var.environment == "prod" ? true : false

  performance_insights_enabled = true
  monitoring_interval          = 60

  tags = local.common_tags
}

output "db_endpoint" { value = aws_db_instance.main.endpoint }
output "db_name" { value = aws_db_instance.main.db_name }
