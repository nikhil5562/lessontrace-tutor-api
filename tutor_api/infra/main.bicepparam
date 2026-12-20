using './main.bicep'

param location = 'centralindia'
param imageTag = 'bootstrap'
param postgresAdminPassword = readEnvironmentVariable('POSTGRES_ADMIN_PASSWORD', '')
param metaApiKey = readEnvironmentVariable('META_API_KEY', '')
param langfusePublicKey = readEnvironmentVariable('LANGFUSE_PUBLIC_KEY', '')
param langfuseSecretKey = readEnvironmentVariable('LANGFUSE_SECRET_KEY', '')
