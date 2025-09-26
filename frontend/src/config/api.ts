// API configuration
export const API_BASE_URL = process.env.NODE_ENV === 'production' 
  ? 'https://тикетовнет.рф' 
  : 'http://localhost:8000'

export const API_ENDPOINTS = {
  // Auth
  LOGIN: '/api/auth/login',
  REGISTER: '/api/auth/register',
  REFRESH: '/api/auth/refresh',
  
  // Users
  ME: '/api/users/me',
  
  // Tasks
  TASKS: '/api/tasks',
  CREATE_TASK: '/api/tasks',
  SELECT_EVENTS: '/api/tasks/{task_id}/select-events',
  
  // Cameras
  CAMERAS: '/api/cameras',
}