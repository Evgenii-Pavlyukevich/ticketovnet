import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import axios from 'axios'
import { useAuth } from '../hooks/useAuth'
import Header from '../components/Header'
import { 
  PlusIcon,
  MagnifyingGlassIcon,
  ClockIcon,
  CheckCircleIcon,
  ExclamationCircleIcon,
  CloudArrowDownIcon,
  PhotoIcon,
  CalendarIcon,
  VideoCameraIcon,
  LinkIcon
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

const TasksPage = () => {
  const [searchTerm, setSearchTerm] = useState('')
  const [filterStatus, setFilterStatus] = useState('all')
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuth()

  useEffect(() => {
    fetchTasks()
  }, [])

  const fetchTasks = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await axios.get('/api/tasks/')
      setTasks(response.data)
    } catch (err: any) {
      console.error('Failed to fetch tasks:', err)
      setError(err.response?.data?.detail || 'Ошибка загрузки задач')
      setTasks([])
    } finally {
      setLoading(false)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />
      case 'processing':
      case 'pending':
        return <ClockIcon className="h-5 w-5 text-yellow-500" />
      case 'failed':
      case 'error':
        return <ExclamationCircleIcon className="h-5 w-5 text-red-500" />
      default:
        return <ClockIcon className="h-5 w-5 text-gray-500" />
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed':
        return 'Завершено'
      case 'processing':
        return 'В обработке'
      case 'pending':
        return 'В очереди'
      case 'failed':
      case 'error':
        return 'Ошибка'
      default:
        return status
    }
  }

  const formatDate = (dateString: string) => {
    try {
      const date = new Date(dateString)
      return date.toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    } catch {
      return dateString
    }
  }

  const filteredTasks = tasks.filter(task => {
    const matchesSearch = task.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         task.description.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesStatus = filterStatus === 'all' || task.status === filterStatus
    return matchesSearch && matchesStatus
  })

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600 mx-auto"></div>
            <p className="mt-4 text-lg text-gray-600">Загрузка задач...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <div className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="md:flex md:items-center md:justify-between">
            <div className="flex-1 min-w-0">
              <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
                Мои задачи
              </h2>
              <p className="mt-1 text-sm text-gray-500">
                История обработки ваших изображений и видеофрагментов
              </p>
            </div>
            <div className="mt-4 flex md:mt-0 md:ml-4">
              <Link
                to="/create-task"
                className="ml-3 inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
              >
                <PlusIcon className="-ml-1 mr-2 h-5 w-5" aria-hidden="true" />
                Создать задачу
              </Link>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="mb-8 bg-white shadow rounded-lg p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="search" className="block text-sm font-medium text-gray-700 mb-2">
                Поиск задач
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <MagnifyingGlassIcon className="h-5 w-5 text-gray-400" />
                </div>
                <input
                  type="text"
                  id="search"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500"
                  placeholder="Найти задачу..."
                />
              </div>
            </div>
            <div>
              <label htmlFor="status" className="block text-sm font-medium text-gray-700 mb-2">
                Фильтр по статусу
              </label>
              <select
                id="status"
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="block w-full px-3 py-2 border border-gray-300 rounded-md leading-5 bg-white focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500"
              >
                <option value="all">Все статусы</option>
                <option value="pending">В очереди</option>
                <option value="processing">В обработке</option>
                <option value="completed">Завершено</option>
                <option value="failed">Ошибка</option>
              </select>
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
                  onClick={fetchTasks}
                  className="mt-2 text-sm text-red-600 hover:text-red-500 underline"
                >
                  Попробовать снова
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Tasks List or Empty State */}
        {filteredTasks.length === 0 ? (
          <div className="text-center py-12">
            <svg
              className="mx-auto h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
              />
            </svg>
            <h3 className="mt-2 text-sm font-medium text-gray-900">Нет задач</h3>
            <p className="mt-1 text-sm text-gray-500">
              {searchTerm || filterStatus !== 'all' 
                ? 'Задачи не найдены по заданным критериям.'
                : 'Начните с создания первой задачи.'
              }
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
          <div className="space-y-6">
            {filteredTasks.map((task) => (
              <TaskCard key={task.id} task={task} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

// TaskCard Component - User-friendly task display
const TaskCard = ({ task }: { task: Task }) => {
  const [subtasks, setSubtasks] = useState<any[]>([])
  const [loadingSubtasks, setLoadingSubtasks] = useState(false)

  // Load subtasks for completed tasks to show download links
  useEffect(() => {
    if (task.status === 'completed' && task.subtasks_completed > 0) {
      loadSubtasks()
    }
  }, [task.id, task.status])

  const loadSubtasks = async () => {
    try {
      setLoadingSubtasks(true)
      const response = await axios.get(`/api/tasks/${task.id}/subtasks`)
      setSubtasks(response.data)
    } catch (error) {
      console.error('Failed to load subtasks:', error)
      setSubtasks([])
    } finally {
      setLoadingSubtasks(false)
    }
  }
  const getTaskTypeText = (taskType: string) => {
    return taskType === 'image_ocr' ? 'Обработка изображения' : 'Обработка текста'
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleIcon className="h-6 w-6 text-green-500" />
      case 'processing':
      case 'pending':
        return <ClockIcon className="h-6 w-6 text-yellow-500" />
      case 'failed':
      case 'error':
        return <ExclamationCircleIcon className="h-6 w-6 text-red-500" />
      default:
        return <ClockIcon className="h-6 w-6 text-gray-500" />
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed':
        return 'Завершено'
      case 'processing':
        return 'В обработке'
      case 'pending':
        return 'В очереди'
      case 'failed':
      case 'error':
        return 'Ошибка'
      default:
        return status
    }
  }

  const formatDate = (dateString: string) => {
    try {
      const date = new Date(dateString)
      return date.toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    } catch {
      return dateString
    }
  }

  const getSuccessMessage = () => {
    if (task.status === 'completed') {
      return `Успешно обработано ${task.subtasks_completed} видеофрагмента${task.subtasks_completed === 1 ? '' : task.subtasks_completed < 5 ? 'а' : 'ов'}`
    }
    return null
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="px-4 py-4 sm:px-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            {getStatusIcon(task.status)}
            <div>
              <h3 className="text-lg font-medium text-gray-900">
                {getTaskTypeText(task.task_type)}
              </h3>
              <p className="text-sm text-gray-500">{getStatusText(task.status)}</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-500">
              <CalendarIcon className="h-4 w-4 inline mr-1" />
              {formatDate(task.created_at)}
            </p>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="px-4 pb-4 sm:px-6">
        {/* Success Message */}
        {task.status === 'completed' && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg">
            <div className="flex items-center">
              <CheckCircleIcon className="h-5 w-5 text-green-500 mr-2" />
              <p className="text-sm text-green-800">
                {getSuccessMessage()}
              </p>
            </div>
          </div>
        )}

        {/* Error Message */}
        {task.error_message && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
            <div className="flex items-center">
              <ExclamationCircleIcon className="h-5 w-5 text-red-500 mr-2" />
              <p className="text-sm text-red-800">{task.error_message}</p>
            </div>
          </div>
        )}

        {/* Progress Bar for Processing Tasks */}
        {task.status === 'processing' && task.progress_percentage > 0 && (
          <div className="mb-4">
            <div className="flex justify-between text-sm text-gray-600 mb-1">
              <span>Прогресс обработки</span>
              <span>{task.progress_percentage}%</span>
            </div>
            <div className="bg-gray-200 rounded-full h-2">
              <div
                className="bg-indigo-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${task.progress_percentage}%` }}
              ></div>
            </div>
          </div>
        )}

        {/* Task Summary */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
          <div className="flex items-center space-x-2">
            <PhotoIcon className="h-5 w-5 text-gray-400" />
            <div>
              <p className="text-sm font-medium text-gray-900">Изображение</p>
              <p className="text-xs text-gray-500">Обработано успешно</p>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <CalendarIcon className="h-5 w-5 text-gray-400" />
            <div>
              <p className="text-sm font-medium text-gray-900">События</p>
              <p className="text-xs text-gray-500">
                Найдено: {task.total_events_found}, выбрано: {task.total_events_selected}
              </p>
            </div>
          </div>

          {task.total_subtasks > 0 && (
            <div className="flex items-center space-x-2">
              <VideoCameraIcon className="h-5 w-5 text-gray-400" />
              <div>
                <p className="text-sm font-medium text-gray-900">Видео</p>
                <p className="text-xs text-gray-500">
                  {task.subtasks_completed}/{task.total_subtasks} готово
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Video Links for Completed Tasks */}
        {task.status === 'completed' && task.subtasks_completed > 0 && (
          <div className="border-t border-gray-200 pt-4">
            <h4 className="text-sm font-medium text-gray-900 mb-3 flex items-center">
              <CloudArrowDownIcon className="h-4 w-4 mr-2" />
              Готовые видеофрагменты
            </h4>
            
            {loadingSubtasks ? (
              <div className="flex items-center justify-center py-4">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-indigo-600"></div>
                <span className="ml-2 text-sm text-gray-500">Загрузка видео...</span>
              </div>
            ) : subtasks.length > 0 ? (
              <div className="space-y-2">
                {subtasks.map((subtask) => (
                  subtask.status === 'completed' && subtask.public_link && (
                    <div key={subtask.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div className="flex-1">
                        <p className="text-sm font-medium text-gray-900">
                          Видеофрагмент с камеры {subtask.camera_name}
                        </p>
                        <p className="text-xs text-gray-500">
                          {subtask.video_date} с {subtask.video_start_time} до {subtask.video_end_time}
                        </p>
                      </div>
                      <a
                        href={subtask.public_link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
                      >
                        <LinkIcon className="h-3 w-3 mr-1" />
                        Скачать
                      </a>
                    </div>
                  )
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 py-2">
                Видеофрагменты обрабатываются...
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default TasksPage