resource "aws_s3_bucket" "raw" {
  bucket = "${var.name_prefix}-raw"
  tags   = var.tags
}

resource "aws_s3_bucket" "curated" {
  bucket = "${var.name_prefix}-curated"
  tags   = var.tags
}

resource "aws_s3_bucket" "athena_results" {
  bucket = "${var.name_prefix}-athena-results"
  tags   = var.tags
}

resource "aws_s3_bucket_versioning" "raw" {
  bucket = aws_s3_bucket.raw.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "all" {
  for_each = {
    raw            = aws_s3_bucket.raw.bucket
    curated        = aws_s3_bucket.curated.bucket
    athena_results = aws_s3_bucket.athena_results.bucket
  }

  bucket = each.value

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "all" {
  for_each = {
    raw            = aws_s3_bucket.raw.id
    curated        = aws_s3_bucket.curated.id
    athena_results = aws_s3_bucket.athena_results.id
  }

  bucket                  = each.value
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
