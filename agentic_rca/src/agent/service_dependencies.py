# agentic_rca/src/agent/service_dependencies.py
"""
Service dependency information for the microservice architecture.
This helps the agent understand which services depend on which others.
"""

SERVICE_DEPENDENCIES = {
    'api_gateway': {
        'dependencies': ['auth_service', 'backend_0', 'backend_1', 'backend_2'],
        'description': 'Routes requests to backend services after authentication'
    },
    'auth_service': {
        'dependencies': ['cache_0', 'database_0'],
        'description': 'Handles authentication, relies on cache for sessions and database for user data'
    },
    'backend_0': {
        'dependencies': ['cache_0', 'database_1'],
        'description': 'Business logic service using cache and database'
    },
    'backend_1': {
        'dependencies': ['cache_0', 'database_2'],
        'description': 'Business logic service using cache and database'
    },
    'backend_2': {
        'dependencies': ['cache_1', 'database_0'],
        'description': 'Business logic service using cache and database'
    },
    'backend_3': {
        'dependencies': ['cache_1', 'database_2'],
        'description': 'Business logic service using cache and database'
    },
    'backend_4': {
        'dependencies': ['cache_0', 'database_1'],
        'description': 'Business logic service using cache and database'
    },
    'backend_5': {
        'dependencies': ['cache_1', 'database_0'],
        'description': 'Business logic service using cache and database'
    },
    'backend_6': {
        'dependencies': ['cache_0', 'database_1', 'database_2'],
        'description': 'Business logic service using cache and multiple databases'
    },
    'backend_7': {
        'dependencies': ['cache_1', 'database_0'],
        'description': 'Business logic service using cache and database'
    },
    'logging': {
        'dependencies': ['cache_0', 'message_queue_0'],
        'description': 'Logging service using cache and message queue'
    },
    'cache_0': {
        'dependencies': [],
        'description': 'Cache service (no dependencies)'
    },
    'cache_1': {
        'dependencies': [],
        'description': 'Cache service (no dependencies)'
    },
    'database_0': {
        'dependencies': [],
        'description': 'Database service (no dependencies)'
    },
    'database_1': {
        'dependencies': [],
        'description': 'Database service (no dependencies)'
    },
    'database_2': {
        'dependencies': [],
        'description': 'Database service (no dependencies)'
    }
}

def get_dependencies(service_name: str):
    """Get the list of services that the given service depends on."""
    return SERVICE_DEPENDENCIES.get(service_name, {}).get('dependencies', [])

def get_service_info(service_name: str):
    """Get full information about a service including its dependencies."""
    return SERVICE_DEPENDENCIES.get(service_name, {'dependencies': [], 'description': 'Unknown service'})