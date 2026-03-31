########################################
# Dev Environment — Terraform Root
########################################

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket         = "sphere-digital-sre-tfstate"
    key            = "dev/terraform.tfstate"
    region         = "eu-west-2"
    dynamodb_table = "terraform-locks"
    encrypt        = true
  }
}

provider "aws" {
  region = "eu-west-2"

  default_tags {
    tags = {
      Project     = "sphere-digital-sre"
      Environment = "dev"
      ManagedBy   = "terraform"
    }
  }
}

module "vpc" {
  source       = "../../modules/vpc"
  project_name = "sphere-sre"
  environment  = "dev"
  vpc_cidr     = "10.0.0.0/16"
}

module "eks" {
  source              = "../../modules/eks"
  project_name        = "sphere-sre"
  environment         = "dev"
  vpc_id              = module.vpc.vpc_id
  private_subnet_ids  = module.vpc.private_subnet_ids
  cluster_version     = "1.29"
  node_instance_types = ["m5.large"]
  node_desired_size   = 2
  node_min_size       = 1
  node_max_size       = 5
}

module "rds" {
  source             = "../../modules/rds"
  project_name       = "sphere-sre"
  environment        = "dev"
  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  instance_class     = "db.t3.small"
  allocated_storage  = 20
}

output "eks_cluster_name" { value = module.eks.cluster_name }
output "eks_endpoint" { value = module.eks.cluster_endpoint }
output "db_endpoint" { value = module.rds.db_endpoint }
