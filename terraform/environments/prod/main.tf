########################################
# Prod Environment — Multi-Region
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
    key            = "prod/terraform.tfstate"
    region         = "eu-west-2"
    dynamodb_table = "terraform-locks"
    encrypt        = true
  }
}

provider "aws" {
  alias  = "primary"
  region = "eu-west-2"

  default_tags {
    tags = {
      Project     = "sphere-digital-sre"
      Environment = "prod"
      ManagedBy   = "terraform"
      Region      = "primary"
    }
  }
}

provider "aws" {
  alias  = "secondary"
  region = "eu-west-1"

  default_tags {
    tags = {
      Project     = "sphere-digital-sre"
      Environment = "prod"
      ManagedBy   = "terraform"
      Region      = "secondary"
    }
  }
}

# Primary Region
module "vpc_primary" {
  source             = "../../modules/vpc"
  project_name       = "sphere-sre"
  environment        = "prod"
  vpc_cidr           = "10.0.0.0/16"
  availability_zones = ["eu-west-2a", "eu-west-2b", "eu-west-2c"]

  providers = { aws = aws.primary }
}

module "eks_primary" {
  source              = "../../modules/eks"
  project_name        = "sphere-sre"
  environment         = "prod"
  vpc_id              = module.vpc_primary.vpc_id
  private_subnet_ids  = module.vpc_primary.private_subnet_ids
  cluster_version     = "1.29"
  node_instance_types = ["m5.xlarge"]
  node_desired_size   = 3
  node_min_size       = 2
  node_max_size       = 10

  providers = { aws = aws.primary }
}

module "rds_primary" {
  source             = "../../modules/rds"
  project_name       = "sphere-sre"
  environment        = "prod"
  vpc_id             = module.vpc_primary.vpc_id
  private_subnet_ids = module.vpc_primary.private_subnet_ids
  instance_class     = "db.r5.large"
  allocated_storage  = 100

  providers = { aws = aws.primary }
}

# Secondary Region (DR)
module "vpc_secondary" {
  source             = "../../modules/vpc"
  project_name       = "sphere-sre"
  environment        = "prod-dr"
  vpc_cidr           = "10.1.0.0/16"
  availability_zones = ["eu-west-1a", "eu-west-1b", "eu-west-1c"]

  providers = { aws = aws.secondary }
}

module "eks_secondary" {
  source              = "../../modules/eks"
  project_name        = "sphere-sre"
  environment         = "prod-dr"
  vpc_id              = module.vpc_secondary.vpc_id
  private_subnet_ids  = module.vpc_secondary.private_subnet_ids
  cluster_version     = "1.29"
  node_instance_types = ["m5.xlarge"]
  node_desired_size   = 2
  node_min_size       = 1
  node_max_size       = 10

  providers = { aws = aws.secondary }
}

output "primary_cluster" { value = module.eks_primary.cluster_name }
output "secondary_cluster" { value = module.eks_secondary.cluster_name }
output "primary_db" { value = module.rds_primary.db_endpoint }
