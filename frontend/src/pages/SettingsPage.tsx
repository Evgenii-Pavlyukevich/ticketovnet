import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'
import axios from 'axios'
import Header from '@/components/Header'
import { 
  PlayIcon,
  CameraIcon,
  CloudIcon,
  UserCircleIcon,
  KeyIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline'

interface Camera {
  id: number
  name: string
  display_name?: string
  description?: string
  location?: string
  is_active: boolean
  total_requests: number
}

const SettingsPage = () => {
  const { user } = useAuth()
  const [cameras, setCameras] = useState<Camera[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  
  const [yandexDiskConnected, setYandexDiskConnected] = useState(false)
  const [yandexDiskFolder, setYandexDiskFolder] = useState('/ТикетовНЕТ/Видео/')
  const [yandexDiskStatus, setYandexDiskStatus] = useState<any>(null)

  const [newCameraName, setNewCameraName] = useState('')
  const [newCameraDisplayName, setNewCameraDisplayName] = useState('')
  const [newCameraLocation, setNewCameraLocation] = useState('')
  const [showAddCamera, setShowAddCamera] = useState(false)

  // Load cameras and Yandex Disk status on component mount
  useEffect(() => {
    loadCameras()
    loadYandexDiskStatus()
  }, [])

  const loadCameras = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('access_token')
      const response = await axios.get('/api/cameras/', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      setCameras(response.data)
    } catch (error: any) {
      console.error('Failed to load cameras:', error)
      setError('Ошибка при загрузке камер')
    } finally {
      setLoading(false)
    }
  }

  const handleAddCamera = async () => {
    if (!newCameraName.trim()) {
      setError('Введите название камеры')
      return
    }

    try {
      setLoading(true)
      setError(null)
      const token = localStorage.getItem('access_token')
      
      const response = await axios.post('/api/cameras/', {
        name: newCameraName.trim(),
        display_name: newCameraDisplayName.trim() || newCameraName.trim(),
        location: newCameraLocation.trim() || undefined
      }, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      
      setCameras([...cameras, response.data])
      setNewCameraName('')
      setNewCameraDisplayName('')
      setNewCameraLocation('')
      setShowAddCamera(false)
    } catch (error: any) {
      console.error('Failed to add camera:', error)
      setError('Ошибка при добавлении камеры')
    } finally {
      setLoading(false)
    }
  }

  const handleRemoveCamera = async (id: number) => {
    try {
      setLoading(true)
      const token = localStorage.getItem('access_token')
      
      // Note: The backend doesn't have a delete endpoint yet, so for now we'll just remove from local state
      // await axios.delete(`/api/cameras/${id}`, {
      //   headers: {
      //     'Authorization': `Bearer ${token}`
      //   }
      // })
      
      setCameras(cameras.filter(c => c.id !== id))
    } catch (error: any) {
      console.error('Failed to remove camera:', error)
      setError('Ошибка при удалении камеры')
    } finally {
      setLoading(false)
    }
  }

  const loadYandexDiskStatus = async () => {
    try {
      const token = localStorage.getItem('access_token')
      const response = await axios.get('/api/yandex-disk/status', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      const status = response.data
      setYandexDiskStatus(status)
      setYandexDiskConnected(status.is_connected)
      if (status.folder_path) {
        setYandexDiskFolder(status.folder_path)
      }
    } catch (error: any) {
      console.error('Failed to load Yandex Disk status:', error)
      setYandexDiskConnected(false)
    }
  }

  const connectYandexDisk = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('access_token')
      const response = await axios.get('/api/yandex-disk/auth/url', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      
      // Open OAuth URL in new window
      const authWindow = window.open(
        response.data.authorization_url,
        'yandex-oauth',
        'width=600,height=700,scrollbars=yes,resizable=yes'
      )
      
      // Listen for OAuth completion
      const checkClosed = setInterval(() => {
        if (authWindow?.closed) {
          clearInterval(checkClosed)
          loadYandexDiskStatus() // Reload status after OAuth
          setLoading(false)
        }
      }, 1000)
    } catch (error: any) {
      console.error('Failed to start OAuth:', error)
      setError('Ошибка при подключении к Яндекс Диску')
      setLoading(false)
    }
  }

  const updateYandexDiskFolder = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('access_token')
      await axios.post('/api/yandex-disk/configure', {
        target_folder_path: yandexDiskFolder
      }, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      await loadYandexDiskStatus()
    } catch (error: any) {
      console.error('Failed to update folder:', error)
      setError('Ошибка при обновлении папки')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <div className="max-w-4xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Настройки</h1>
            <p className="mt-2 text-gray-600">
              Управляйте подключением камер и настройками Яндекс Диска
            </p>
          </div>

          <div className="space-y-8">
            {/* Profile section */}
            <div className="card">
              <div className="flex items-center mb-4">
                <UserCircleIcon className="h-6 w-6 text-gray-400 mr-2" />
                <h2 className="text-lg font-semibold text-gray-900">Профиль</h2>
              </div>
              
              <div className="space-y-4">
                <div>
                  <label className="label">Имя</label>
                  <input
                    type="text"
                    className="input"
                    value={user?.full_name || ''}
                    disabled
                  />
                </div>
                <div>
                  <label className="label">Email</label>
                  <input
                    type="email"
                    className="input"
                    value={user?.email || ''}
                    disabled
                  />
                </div>
                <p className="text-sm text-gray-500">
                  Для изменения данных профиля обратитесь в техподдержку
                </p>
              </div>
            </div>

            {/* Camera settings */}
            <div className="card">
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center">
                  <CameraIcon className="h-6 w-6 text-gray-400 mr-2" />
                  <h2 className="text-lg font-semibold text-gray-900">Настройка камер</h2>
                </div>
                <button
                  onClick={() => setShowAddCamera(true)}
                  className="btn btn-secondary btn-sm"
                >
                  Добавить камеру
                </button>
              </div>

              {/* Instructions */}
              <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <h3 className="text-sm font-medium text-blue-800 mb-2">
                  Инструкция по подключению камер:
                </h3>
                <ol className="text-sm text-blue-700 space-y-1">
                  <li>1. Войдите в ваш личный кабинет на <strong>ipeye.ru</strong></li>
                  <li>2. Перейдите в настройки камеры → "Общий доступ"</li>
                  <li>3. Добавьте пользователя: <strong>gekapavl1997@gmail.com</strong></li>
                  <li>4. Выберите права: "Просмотр архива"</li>
                  <li>5. Скопируйте точное название камеры и добавьте ниже</li>
                </ol>
              </div>

              {/* Error Display */}
              {error && (
                <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}

              {/* Add camera form */}
              {showAddCamera && (
                <div className="mb-6 p-4 border border-gray-200 rounded-lg bg-gray-50">
                  <h3 className="text-sm font-medium text-gray-900 mb-3">Добавить новую камеру</h3>
                  <div className="space-y-3">
                    <input
                      type="text"
                      placeholder="Точное название камеры (например: 2_WB_выдача)"
                      className="input w-full"
                      value={newCameraName}
                      onChange={(e) => setNewCameraName(e.target.value)}
                      required
                    />
                    <input
                      type="text"
                      placeholder="Отображаемое название (опционально)"
                      className="input w-full"
                      value={newCameraDisplayName}
                      onChange={(e) => setNewCameraDisplayName(e.target.value)}
                    />
                    <input
                      type="text"
                      placeholder="Расположение (например: Выдача, Склад)"
                      className="input w-full"
                      value={newCameraLocation}
                      onChange={(e) => setNewCameraLocation(e.target.value)}
                    />
                    <div className="flex gap-3">
                      <button 
                        onClick={handleAddCamera} 
                        className="btn btn-primary"
                        disabled={loading || !newCameraName.trim()}
                      >
                        {loading ? 'Добавление...' : 'Добавить'}
                      </button>
                      <button 
                        onClick={() => {
                          setShowAddCamera(false)
                          setNewCameraName('')
                          setNewCameraDisplayName('')
                          setNewCameraLocation('')
                          setError(null)
                        }}
                        className="btn btn-secondary"
                        disabled={loading}
                      >
                        Отмена
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* Camera list */}
              <div className="space-y-3">
                {loading && cameras.length === 0 && (
                  <div className="text-center py-8">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
                    <p className="mt-2 text-sm text-gray-500">Загрузка камер...</p>
                  </div>
                )}

                {cameras.map((camera) => (
                  <div key={camera.id} className="flex items-center justify-between p-3 border border-gray-200 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className={`w-3 h-3 rounded-full ${
                        camera.is_active ? 'bg-green-500' : 'bg-gray-400'
                      }`} />
                      <div>
                        <div className="font-medium text-gray-900">
                          {camera.display_name || camera.name}
                        </div>
                        {camera.display_name && camera.display_name !== camera.name && (
                          <div className="text-sm text-gray-500">{camera.name}</div>
                        )}
                        {camera.location && (
                          <div className="text-xs text-gray-400">{camera.location}</div>
                        )}
                      </div>
                      {camera.is_active ? (
                        <CheckCircleIcon className="h-5 w-5 text-green-500" />
                      ) : (
                        <ExclamationTriangleIcon className="h-5 w-5 text-gray-400" />
                      )}
                    </div>
                    
                    <div className="flex items-center space-x-3">
                      <div className="text-right">
                        <div className={`text-sm ${
                          camera.is_active ? 'text-green-600' : 'text-gray-500'
                        }`}>
                          {camera.is_active ? 'Активна' : 'Неактивна'}
                        </div>
                        {camera.total_requests > 0 && (
                          <div className="text-xs text-gray-400">
                            Запросов: {camera.total_requests}
                          </div>
                        )}
                      </div>
                      <button
                        onClick={() => handleRemoveCamera(camera.id)}
                        className="text-red-600 hover:text-red-700 text-sm"
                        disabled={loading}
                      >
                        Удалить
                      </button>
                    </div>
                  </div>
                ))}

                {!loading && cameras.length === 0 && (
                  <div className="text-center py-8">
                    <CameraIcon className="mx-auto h-12 w-12 text-gray-400" />
                    <h3 className="mt-2 text-sm font-medium text-gray-900">Нет настроенных камер</h3>
                    <p className="mt-1 text-sm text-gray-500">
                      Добавьте первую камеру для начала работы с видео
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Yandex Disk settings */}
            <div className="card">
              <div className="flex items-center mb-6">
                <CloudIcon className="h-6 w-6 text-gray-400 mr-2" />
                <h2 className="text-lg font-semibold text-gray-900">Яндекс Диск</h2>
              </div>

              {yandexDiskConnected ? (
                <div className="space-y-4">
                  <div className="flex items-center space-x-3 p-3 bg-green-50 border border-green-200 rounded-lg">
                    <CheckCircleIcon className="h-5 w-5 text-green-500" />
                    <span className="text-green-800 font-medium">Яндекс Диск подключен</span>
                  </div>
                  
                  <div>
                    <label className="label">Папка для сохранения видео</label>
                    <input
                      type="text"
                      className="input"
                      value={yandexDiskFolder}
                      onChange={(e) => setYandexDiskFolder(e.target.value)}
                      placeholder="/ТикетовНЕТ/Видео/"
                    />
                    <p className="mt-1 text-sm text-gray-500">
                      Готовые видеофайлы будут автоматически сохраняться в эту папку
                    </p>
                  </div>

                  <div className="flex space-x-3">
                    <button 
                      className="btn btn-secondary"
                      onClick={updateYandexDiskFolder}
                      disabled={loading}
                    >
                      {loading ? 'Обновление...' : 'Обновить папку'}
                    </button>
                    <button
                      onClick={() => setYandexDiskConnected(false)}
                      className="btn btn-danger"
                      disabled={loading}
                    >
                      Отключить Яндекс Диск
                    </button>
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center space-x-3 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <ExclamationTriangleIcon className="h-5 w-5 text-yellow-500" />
                    <span className="text-yellow-800 font-medium">Яндекс Диск не подключен</span>
                  </div>
                  
                  <p className="text-gray-600">
                    Подключите Яндекс Диск для автоматического сохранения готовых видеофайлов
                  </p>
                  
                  <button
                    onClick={connectYandexDisk}
                    className="btn btn-primary"
                    disabled={loading}
                  >
                    {loading ? 'Подключение...' : 'Подключить Яндекс Диск'}
                  </button>
                </div>
              )}
            </div>

            {/* Security section */}
            <div className="card">
              <div className="flex items-center mb-4">
                <KeyIcon className="h-6 w-6 text-gray-400 mr-2" />
                <h2 className="text-lg font-semibold text-gray-900">Безопасность</h2>
              </div>
              
              <div className="space-y-4">
                <button className="btn btn-secondary">
                  Изменить пароль
                </button>
                
                <div className="p-3 bg-gray-50 border border-gray-200 rounded-lg">
                  <p className="text-sm text-gray-700">
                    <strong>Важно:</strong> Мы не храним ваши пароли от системы видеонаблюдения. 
                    Доступ к камерам предоставляется через систему "общего доступа" в ipeye.ru.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default SettingsPage