targetScope = 'resourceGroup'

param location string = resourceGroup().location
@description('Standard is free for 12 months on new or student subscriptions; switch to Basic afterwards because Standard costs more.')
@allowed(['Basic', 'Standard'])
param acrSku string = 'Standard'
param budgetAmount int = 5
param budgetContactEmails array = []
@description('Must be a fixed YYYY-MM-01T00:00:00Z value and stay unchanged after budget creation.')
param budgetStartDate string = ''
param postgresAdminUser string = 'tutoradmin'
@secure()
param postgresAdminPassword string
@secure()
param metaApiKey string
param langfusePublicKey string = ''
@secure()
param langfuseSecretKey string
param langfuseHost string = 'https://cloud.langfuse.com'
param imageTag string = 'bootstrap'

var suffix = uniqueString(resourceGroup().id)
var appName = 'tutor-api'
var databaseName = 'tutor'
var acrPullRoleDefinitionId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'
var postgresHost = postgres.properties.fullyQualifiedDomainName
var isBootstrap = imageTag == 'bootstrap'
var appPort = isBootstrap ? 80 : 8000
var probePath = isBootstrap ? '/' : '/health'
var readinessPath = isBootstrap ? '/' : '/ready'
var databaseUrl = 'postgresql+psycopg://${uriComponent(postgresAdminUser)}:${uriComponent(postgresAdminPassword)}@${postgresHost}:5432/${databaseName}?sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt'
var appImage = isBootstrap
  ? 'mcr.microsoft.com/k8se/quickstart:latest'
  : '${acr.properties.loginServer}/lessontrace-tutor-api:${imageTag}'
var appSecrets = concat(
  [
    {
      name: 'database-url'
      value: databaseUrl
    }
    {
      name: 'meta-api-key'
      value: metaApiKey
    }
  ],
  empty(langfuseSecretKey)
    ? []
    : [
        {
          name: 'langfuse-secret-key'
          value: langfuseSecretKey
        }
      ]
)
var appEnvironment = concat(
  [
    {
      name: 'DATABASE_URL'
      secretRef: 'database-url'
    }
    {
      name: 'META_API_KEY'
      secretRef: 'meta-api-key'
    }
    {
      name: 'LANGFUSE_HOST'
      value: langfuseHost
    }
    {
      name: 'MODEL_CACHE_DIR'
      value: '/app/models'
    }
  ],
  empty(langfusePublicKey)
    ? []
    : [
        {
          name: 'LANGFUSE_PUBLIC_KEY'
          value: langfusePublicKey
        }
      ],
  empty(langfuseSecretKey)
    ? []
    : [
        {
          name: 'LANGFUSE_SECRET_KEY'
          secretRef: 'langfuse-secret-key'
        }
      ]
)

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: 'lessontrace-logs-${suffix}'
  location: location
  properties: {
    retentionInDays: 30
    sku: {
      name: 'PerGB2018'
    }
  }
}

resource containerEnvironment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'lessontrace-env-${suffix}'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
        minimumCount: 0
        maximumCount: 0
      }
    ]
  }
}

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: 'lessontrace${suffix}'
  location: location
  sku: {
    name: acrSku
  }
  properties: {
    adminUserEnabled: false
  }
}

resource monthlyBudget 'Microsoft.Consumption/budgets@2026-06-01' = if (!empty(budgetContactEmails) && !empty(budgetStartDate)) {
  name: 'tutor-api-monthly-budget'
  properties: {
    amount: budgetAmount
    category: 'Cost'
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: budgetStartDate
    }
    notifications: {
      Actual_GreaterThan_50_Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 50
        thresholdType: 'Actual'
        contactEmails: budgetContactEmails
      }
      Actual_GreaterThan_80_Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 80
        thresholdType: 'Actual'
        contactEmails: budgetContactEmails
      }
      Actual_GreaterThan_100_Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Actual'
        contactEmails: budgetContactEmails
      }
      Forecasted_GreaterThan_100_Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Forecasted'
        contactEmails: budgetContactEmails
      }
    }
  }
}

resource pullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'lessontrace-acr-pull-${suffix}'
  location: location
}

resource acrPullRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(acr.id, pullIdentity.id, acrPullRoleDefinitionId)
  scope: acr
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      acrPullRoleDefinitionId
    )
    principalId: pullIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: 'lessontrace-pg-${suffix}'
  location: location
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    administratorLogin: postgresAdminUser
    administratorLoginPassword: postgresAdminPassword
    version: '16'
    storage: {
      storageSizeGB: 32
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
    network: {
      publicNetworkAccess: 'Enabled'
    }
  }
}

resource postgresFirewall 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = {
  parent: postgres
  name: 'allow-azure-services'
  dependsOn: [
    postgresSsl
  ]
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource postgresExtensions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2024-08-01' = {
  parent: postgres
  name: 'azure.extensions'
  properties: {
    value: 'VECTOR'
    source: 'user-override'
  }
}

resource postgresSsl 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2024-08-01' = {
  parent: postgres
  name: 'require_secure_transport'
  dependsOn: [
    postgresExtensions
  ]
  properties: {
    value: 'ON'
    source: 'user-override'
  }
}

resource tutorDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: postgres
  name: databaseName
  dependsOn: [
    postgresSsl
  ]
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource containerApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: appName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${pullIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerEnvironment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: appPort
        transport: 'auto'
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: pullIdentity.id
        }
      ]
      secrets: appSecrets
    }
    template: {
      containers: [
        {
          name: 'api'
          image: appImage
          resources: {
            cpu: 1
            memory: '2Gi'
          }
          env: appEnvironment
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: probePath
                port: appPort
              }
              periodSeconds: 2
              failureThreshold: 36
            }
            {
              type: 'Liveness'
              httpGet: {
                path: probePath
                port: appPort
              }
              initialDelaySeconds: 10
              periodSeconds: 20
            }
            {
              type: 'Readiness'
              httpGet: {
                path: readinessPath
                port: appPort
              }
              initialDelaySeconds: 5
              periodSeconds: 10
              failureThreshold: 8
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 2
        rules: [
          {
            name: 'http-concurrency'
            http: {
              metadata: {
                concurrentRequests: '20'
              }
            }
          }
        ]
      }
    }
  }
}

resource releaseJob 'Microsoft.App/jobs@2024-03-01' = {
  name: 'tutor-release'
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${pullIdentity.id}': {}
    }
  }
  properties: {
    environmentId: containerEnvironment.id
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 1800
      replicaRetryLimit: 0
      manualTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: pullIdentity.id
        }
      ]
      secrets: appSecrets
    }
    template: {
      containers: [
        {
          name: 'release'
          image: appImage
          command: [
            'python'
            '-m'
            'tutor.release'
          ]
          resources: {
            cpu: 1
            memory: '2Gi'
          }
          env: appEnvironment
        }
      ]
    }
  }
}

output appFqdn string = containerApp.properties.configuration.ingress.fqdn
output acrLoginServer string = acr.properties.loginServer
output releaseJobName string = releaseJob.name
output imageTag string = imageTag
