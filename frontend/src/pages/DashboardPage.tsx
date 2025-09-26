import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import axios from 'axios'
import { useAuth } from '@/hooks/useAuth'
import Header from '@/components/Header'
import { 
  PlusIcon, 
  ClockIcon, 
  CheckCircleIcon, 
  ExclamationCircleIcon,
  PlayIcon,
  DocumentTextIcon,
  UserCircleIcon,
  Cog6ToothIcon
} from '@heroicons/react/24/outline'

interface Task {
  id: number
  title: string
  description: string
  task_type: string
  status: string
  total_events_found: number
  total_events_selected: number
  total_subtasks: number
  subtasks_completed: number
  subtasks_failed: number
  progress_percentage: number
  error_message: string | null
  created_at: string
}

interface Stats {
  total: number
  pending: number
  processing: number
  completed: number
  failed: number
}

const DashboardPage = () => {
  const { user, logout } = useAuth()
  const [tasks, setTasks] = useState<Task[]>([])
  const [stats, setStats] = useState<Stats>({
    total: 0,
    pending: 0,
    processing: 0,
    completed: 0,
    failed: 0
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await axios.get('/api/tasks/')
      const fetchedTasks = response.data

      setTasks(fetchedTasks)
      calculateStats(fetchedTasks)
    } catch (err: any) {
      console.error('Failed to fetch dashboard data:', err)
      setError(err.response?.data?.detail || 'Ошибка загрузки данных')
    } finally {
      setLoading(false)
    }
  }

  const calculateStats = (tasks: Task[]) => {
    const stats = {
      total: tasks.length,
      pending: tasks.filter(t => t.status === 'pending').length,
      processing: tasks.filter(t => t.status === 'processing').length,
      completed: tasks.filter(t => t.status === 'completed').length,
      failed: tasks.filter(t => t.status === 'failed' || t.status === 'error').length
    }
    setStats(stats)
  }

  const formatRelativeTime = (dateString: string) => {
    try {
      const date = new Date(dateString)
      const now = new Date()
      const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000)

      if (diffInSeconds < 60) return 'менее минуты назад'
      if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} мин назад`
      if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} ч назад`
      return `${Math.floor(diffInSeconds / 86400)} дн назад`
    } catch {
      return dateString
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-600 bg-green-100'
      case 'processing':
        return 'text-yellow-600 bg-yellow-100'
      case 'pending':
        return 'text-blue-600 bg-blue-100'
      case 'failed':
      case 'error':
        return 'text-red-600 bg-red-100'
      default:
        return 'text-gray-600 bg-gray-100'
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed': return 'Завершено'
      case 'processing': return 'В обработке'
      case 'pending': return 'В очереди'
      case 'failed':
      case 'error': return 'Ошибка'
      default: return status
    }
  }

  if (loading) {
      return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <div className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
          <div className="text-center">
            <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600 mx-auto"></div>
            <p className="mt-4 text-lg text-gray-600">Загрузка данных...</p>
          </div>
        </div>
      </div>
    )
  }

  const recentTasks = tasks
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 3)

  const statItems = [
    { name: 'Всего задач', value: stats.total.toString(), icon: DocumentTextIcon, color: 'text-blue-600' },
    { name: 'В обработке', value: (stats.pending + stats.processing).toString(), icon: ClockIcon, color: 'text-yellow-600' },
    { name: 'Завершено', value: stats.completed.toString(), icon: CheckCircleIcon, color: 'text-green-600' },
    { name: 'С ошибками', value: stats.failed.toString(), icon: ExclamationCircleIcon, color: 'text-red-600' },
  ]

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="md:flex md:items-center md:justify-between">
            <div className="flex-1 min-w-0">
              <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
                Добро пожаловать, {user?.email || 'Пользователь'}!
              </h2>
              <p className="mt-1 text-sm text-gray-500">
                Управляйте задачами по обработке видео из вашей системы видеонаблюдения
              </p>
            </div>
            <div className="mt-4 flex space-x-3 md:mt-0 md:ml-4">
              <Link
                to="/settings"
                className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
              >
                <Cog6ToothIcon className="-ml-1 mr-2 h-5 w-5 text-gray-400" />
                Настройки
              </Link>
              <Link
                to="/create-task"
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
              >
                <PlusIcon className="-ml-1 mr-2 h-5 w-5" />
                Создать задачу
              </Link>
            </div>
          </div>
        </div>

        {/* Error State */}
        {error && (
          <div className="mb-8 bg-red-50 border border-red-200 rounded-md p-4">
            <div className="flex">
              <div className="flex-shrink-0">
                <ExclamationCircleIcon className="h-5 w-5 text-red-400" />
              </div>
              <div className="ml-3">
                <p className="text-sm text-red-700">{error}</p>
                <button
                  onClick={fetchDashboardData}
                  className="mt-2 text-sm text-red-600 hover:text-red-500 underline"
                >
                  Попробовать снова
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Quick Actions */}
        <div className="mb-8">
          <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Быстрые действия</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Link
              to="/create-task"
              className="relative group bg-white p-6 rounded-lg shadow-sm border border-gray-200 hover:border-gray-300 hover:shadow-md transition-all duration-200"
            >
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <PlusIcon className="h-8 w-8 text-indigo-600" />
                </div>
                <div className="ml-4">
                  <h4 className="text-lg font-medium text-gray-900 group-hover:text-indigo-600">
                    Создать новую задачу
                  </h4>
                  <p className="text-sm text-gray-500">
                    Загрузить скриншот или ввести события для обработки видео
                  </p>
                </div>
              </div>
            </Link>
            <Link
              to="/settings"
              className="relative group bg-white p-6 rounded-lg shadow-sm border border-gray-200 hover:border-gray-300 hover:shadow-md transition-all duration-200"
            >
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <Cog6ToothIcon className="h-8 w-8 text-indigo-600" />
                </div>
                <div className="ml-4">
                  <h4 className="text-lg font-medium text-gray-900 group-hover:text-indigo-600">
                    Настроить камеры
                  </h4>
                  <p className="text-sm text-gray-500">
                    Управление доступом к камерам и подключением Яндекс Диска
                  </p>
                </div>
              </div>
            </Link>
          </div>
        </div>

        {/* Statistics */}
        <div className="mb-8">
          <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Статистика</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {statItems.map((stat) => (
              <div key={stat.name} className="bg-white overflow-hidden shadow-sm rounded-lg">
                <div className="p-5">
                  <div className="flex items-center">
                    <div className="flex-shrink-0">
                      <stat.icon className={`h-6 w-6 ${stat.color}`} />
                    </div>
                    <div className="ml-5 w-0 flex-1">
                      <dl>
                        <dt className="text-sm font-medium text-gray-500 truncate">{stat.name}</dt>
                        <dd className="text-lg font-medium text-gray-900">{stat.value}</dd>
                      </dl>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Tasks */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg leading-6 font-medium text-gray-900">Последние задачи</h3>
            {tasks.length > 0 && (
              <Link
                to="/tasks"
                className="text-sm text-indigo-600 hover:text-indigo-500 font-medium"
              >
                Смотреть все
              </Link>
            )}
          </div>
          
          {recentTasks.length === 0 ? (
            <div className="text-center py-12 bg-white rounded-lg shadow-sm border border-gray-200">
              <DocumentTextIcon className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">Нет задач</h3>
              <p className="mt-1 text-sm text-gray-500">
                Создайте первую задачу для обработки видео
              </p>
              <div className="mt-6">
                <Link
                  to="/create-task"
                  className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
                >
                  <PlusIcon className="-ml-1 mr-2 h-5 w-5" />
                  Создать задачу
                </Link>
              </div>
            </div>
          ) : (
            <div className="bg-white shadow-sm rounded-lg divide-y divide-gray-200">
              {recentTasks.map((task) => (
                <div key={task.id} className="p-6 hover:bg-gray-50">
                  <div className="flex items-center justify-between">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-3">
                        <h4 className="text-sm font-medium text-indigo-600 truncate">
                          {task.title}
                        </h4>
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(task.status)}`}>
                          {getStatusText(task.status)}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-gray-500 truncate">
                        {task.description}
                      </p>
                      <div className="mt-2 flex items-center text-sm text-gray-500">
                        <span>
                          {task.total_events_found > 0 
                            ? `${task.total_events_found} событий` 
                            : 'События не найдены'
                          }
                        </span>
                        <span className="mx-1">•</span>
                        <span>{formatRelativeTime(task.created_at)}</span>
                      </div>
                    </div>
                    <div className="flex-shrink-0 ml-4">
                      <Link
                        to={`/tasks/${task.id}`}
                        className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
                      >
                        Подробнее
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default DashboardPage