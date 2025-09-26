import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import axios from 'axios'
import Header from '@/components/Header'
import { 
  ArrowLeftIcon,
  DocumentArrowUpIcon,
  PhotoIcon,
  CheckCircleIcon
} from '@heroicons/react/24/outline'

interface RecognizedEvent {
  id: number
  date: string
  time: string
  description: string
  event_category: string
  paired_with_event_id?: number
  video_start_time?: string
  video_end_time?: string
}

const CreateTaskPage = () => {
  const navigate = useNavigate()
  const [step, setStep] = useState(1)
  const [textInput, setTextInput] = useState('')
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([])
  const [uploadedFile, setUploadedFile] = useState<File | null>(null) // Keep for backward compatibility
  const [recognizedEvents, setRecognizedEvents] = useState<RecognizedEvent[]>([])
  const [selectedEvents, setSelectedEvents] = useState<number[]>([])
  const [currentTaskId, setCurrentTaskId] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp']
    },
    onDrop: (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        setUploadedFiles(prev => [...prev, ...acceptedFiles])
        setUploadedFile(acceptedFiles[0]) // Keep first file for backward compatibility
        setTextInput('') // Clear text input if files are uploaded
      }
    },
    maxFiles: 10 // Allow up to 10 files
  })

  const removeFile = (indexToRemove: number) => {
    setUploadedFiles(prev => prev.filter((_, index) => index !== indexToRemove))
    if (indexToRemove === 0) {
      // If removing the first file, update the backward compatibility file
      const remainingFiles = uploadedFiles.filter((_, index) => index !== indexToRemove)
      setUploadedFile(remainingFiles.length > 0 ? remainingFiles[0] : null)
    }
  }

  const handleRecognizeEvents = async () => {
    if (!textInput.trim() && uploadedFiles.length === 0) {
      setError('Пожалуйста, введите текст или загрузите изображение')
      return
    }

    setLoading(true)
    setError(null)
    
    try {
      let response
      
      if (uploadedFiles.length > 0) {
        // Create task with image upload(s)
        const formData = new FormData()
        
        if (uploadedFiles.length === 1) {
          // Single file - use backward compatibility
          formData.append('image_file', uploadedFiles[0])
        } else {
          // Multiple files - use new API
          uploadedFiles.forEach(file => {
            formData.append('image_files', file)
          })
        }
        
        formData.append('task_type', 'image_ocr')
        
        response = await axios.post('/api/tasks/', formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        })
      } else {
        // Create task with text input
        const formData = new FormData()
        formData.append('text_input', textInput.trim())
        formData.append('task_type', 'text_input')
        
        response = await axios.post('/api/tasks/', formData)
      }
      
      const taskId = response.data.id
      setCurrentTaskId(taskId)
      
      // Wait for event processing to complete
      let attempts = 0
      const maxAttempts = 30 // Wait up to 30 seconds
      
      while (attempts < maxAttempts) {
        await new Promise(resolve => setTimeout(resolve, 1000)) // Wait 1 second
        
        const taskResponse = await axios.get(`/api/tasks/${taskId}`)
        const task = taskResponse.data
        
        if (task.status === 'failed' || task.status === 'error') {
          throw new Error(task.error_message || 'Ошибка при обработке событий')
        }
        
        if (task.total_events_found > 0) {
          // Events found, get them
          const eventsResponse = await axios.get(`/api/tasks/${taskId}/events`)
          const events = eventsResponse.data.map((event: any, index: number) => {
            console.log('Raw event from API:', event);
            return {
              id: event.id || index + 1,
              date: event.event_date,
              time: event.event_time,
              description: event.description,
              event_category: event.event_category || 'general',
              paired_with_event_id: event.paired_with_event_id,
              video_start_time: event.video_start_time,
              video_end_time: event.video_end_time
            };
          })
          
          console.log('Mapped events:', events);
          console.log('Grouped events will be:', events.reduce((groups, event) => {
            const category = event.event_category
            if (!groups[category]) {
              groups[category] = []
            }
            groups[category].push(event)
            return groups
          }, {} as Record<string, any[]>))
          
          setRecognizedEvents(events)
          setSelectedEvents(events.map((e: any) => e.id))
          setStep(2)
          setLoading(false)
          return
        }
        
        attempts++
      }
      
      // If we get here, no events were found after waiting
      throw new Error('События не найдены в тексте или изображении')
      
    } catch (error: any) {
      console.error('Recognition error:', error)
      
      // Safely extract error message, ensuring it's always a string
      let errorMessage = 'Ошибка при распознавании событий'
      
      if (error.response?.data?.detail) {
        // Handle both string and object error details
        if (typeof error.response.data.detail === 'string') {
          errorMessage = error.response.data.detail
        } else if (typeof error.response.data.detail === 'object') {
          // Convert object to readable string
          errorMessage = JSON.stringify(error.response.data.detail)
        }
      } else if (error.message && typeof error.message === 'string') {
        errorMessage = error.message
      }
      
      setError(errorMessage)
      setLoading(false)
    }
  }

  const handleToggleEvent = (eventId: number) => {
    const event = recognizedEvents.find(e => e.id === eventId)
    if (!event) return

    // If this event is paired, we need to toggle both events in the pair
    if (event.paired_with_event_id) {
      const pairedEventId = event.paired_with_event_id
      const isCurrentlySelected = selectedEvents.includes(eventId)
      
      if (isCurrentlySelected) {
        // Remove both events from selection
        setSelectedEvents(prev => 
          prev.filter(id => id !== eventId && id !== pairedEventId)
        )
      } else {
        // Add both events to selection
        setSelectedEvents(prev => {
          const newSelection = [...prev]
          if (!newSelection.includes(eventId)) newSelection.push(eventId)
          if (!newSelection.includes(pairedEventId)) newSelection.push(pairedEventId)
          return newSelection
        })
      }
    } else {
      // Regular single event toggle
      setSelectedEvents(prev => 
        prev.includes(eventId) 
          ? prev.filter(id => id !== eventId)
          : [...prev, eventId]
      )
    }
  }

  // Group events by category
  const groupedEvents = recognizedEvents.reduce((groups, event) => {
    const category = event.event_category
    if (!groups[category]) {
      groups[category] = []
    }
    groups[category].push(event)
    return groups
  }, {} as Record<string, RecognizedEvent[]>)

  // Helper function to find paired event
  const findPairedEvent = (event: RecognizedEvent): RecognizedEvent | null => {
    if (!event.paired_with_event_id) return null
    return recognizedEvents.find(e => e.id === event.paired_with_event_id) || null
  }

  // Helper function to get video duration description
  const getVideoDuration = (event: RecognizedEvent): string => {
    if (event.paired_with_event_id) {
      const pairedEvent = findPairedEvent(event)
      if (pairedEvent) {
        return `Полное взаимодействие: ${event.time} - ${pairedEvent.time}`
      }
    }
    return `${event.time} ± 1 мин`
  }

  // Helper function to group paired events for display
  const groupPairedEvents = (events: RecognizedEvent[]) => {
    const processedIds = new Set<number>()
    const result: Array<{
      type: 'single' | 'paired'
      events: RecognizedEvent[]
      id: number
    }> = []

    events.forEach(event => {
      if (processedIds.has(event.id)) return

      if (event.paired_with_event_id) {
        const pairedEvent = events.find(e => e.id === event.paired_with_event_id)
        if (pairedEvent && !processedIds.has(pairedEvent.id)) {
          // Create a paired group (always put the earlier event first)
          const [firstEvent, secondEvent] = event.id < pairedEvent.id ? [event, pairedEvent] : [pairedEvent, event]
          result.push({
            type: 'paired',
            events: [firstEvent, secondEvent],
            id: firstEvent.id // Use the first event's ID as the group ID
          })
          processedIds.add(event.id)
          processedIds.add(pairedEvent.id)
        }
      } else {
        // Single event
        result.push({
          type: 'single',
          events: [event],
          id: event.id
        })
        processedIds.add(event.id)
      }
    })

    return result
  }

  const handleCreateTask = async () => {
    if (selectedEvents.length === 0) {
      setError('Пожалуйста, выберите хотя бы одно событие')
      return
    }

    if (!currentTaskId) {
      setError('Ошибка: ID задачи не найден')
      return
    }

    setLoading(true)
    setError(null)
    
    try {
      // Select the chosen events
      await axios.post(`/api/tasks/${currentTaskId}/select-events`, {
        event_ids: selectedEvents
      })
      
      // Navigate to tasks page
      navigate('/tasks')
      
    } catch (error: any) {
      console.error('Task creation error:', error)
      
      // Safely extract error message, ensuring it's always a string
      let errorMessage = 'Ошибка при создании задачи'
      
      if (error.response?.data?.detail) {
        // Handle both string and object error details
        if (typeof error.response.data.detail === 'string') {
          errorMessage = error.response.data.detail
        } else if (typeof error.response.data.detail === 'object') {
          // Convert object to readable string
          errorMessage = JSON.stringify(error.response.data.detail)
        }
      } else if (error.message && typeof error.message === 'string') {
        errorMessage = error.message
      }
      
      setError(errorMessage)
      setLoading(false)
    }
  }

  const handleBack = () => {
    if (step === 2) {
      setStep(1)
      setRecognizedEvents([])
      setSelectedEvents([])
      setCurrentTaskId(null)
    } else {
      navigate('/tasks')
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      {/* Navigation */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="py-4">
            <button
              onClick={handleBack}
              className="inline-flex items-center text-sm font-medium text-gray-500 hover:text-gray-700"
            >
              <ArrowLeftIcon className="h-4 w-4 mr-1" />
              Назад
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
        {step === 1 && (
          <div className="bg-white shadow-sm rounded-lg">
            <div className="px-6 py-8">
              <h1 className="text-2xl font-bold text-gray-900 mb-8">
                Создать новую задачу
              </h1>

              {/* Error Display */}
              {error && (
                <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}

              {/* Enhanced Text Input */}
              <div className="mb-8">
                <div className="relative">
                  <label htmlFor="text-input" className="block text-lg font-semibold text-gray-800 mb-4 flex items-center">
                    <div className="w-2 h-2 bg-indigo-500 rounded-full mr-3"></div>
                    Введите текст с временными метками
                  </label>
                  <div className="relative">
                    <textarea
                      id="text-input"
                      value={textInput}
                      onChange={(e) => {
                        setTextInput(e.target.value)
                        if (e.target.value.trim()) {
                          setUploadedFiles([]) // Clear files if text is entered
                          setUploadedFile(null)
                        }
                      }}
                      rows={8}
                      className="block w-full border-2 border-gray-200 rounded-xl shadow-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-all duration-200 bg-gradient-to-br from-gray-50 to-white p-4 text-gray-900 placeholder-gray-500 resize-none"
                      placeholder="📅 Пример формата:

12.09.2025 в 14:30 - Товар выдан клиенту
12.09.2025 в 15:45 - Клиент отказался от товара  
12.09.2025 в 16:20 - На примерку
12.09.2025 в 16:35 - Снят с примерки

💡 Вставьте любой текст с датами и временем - ИИ автоматически найдет все события"
                      disabled={loading}
                    />
                    {textInput && (
                      <div className="absolute top-3 right-3">
                        <div className="bg-green-100 text-green-800 text-xs px-2 py-1 rounded-full">
                          ✓ Текст введен
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Enhanced Multi-File Upload */}
              <div className="mb-8">
                <div className="relative">
                  <label className="block text-lg font-semibold text-gray-800 mb-4 flex items-center">
                    <div className="w-2 h-2 bg-purple-500 rounded-full mr-3"></div>
                    Или загрузите скриншоты
                    <span className="ml-2 text-sm font-normal text-gray-500">(до 10 файлов)</span>
                  </label>

                  {/* Always Visible Upload Zone */}
                  <div
                    {...getRootProps()}
                    className={`relative border-2 border-dashed rounded-xl cursor-pointer transition-all duration-300 ${
                      isDragActive 
                        ? 'border-indigo-400 bg-indigo-50 shadow-lg scale-105' 
                        : uploadedFiles.length > 0
                          ? 'border-purple-300 bg-purple-50 hover:border-purple-400 hover:shadow-md'
                          : 'border-gray-300 hover:border-gray-400 hover:shadow-sm'
                    } ${loading ? 'pointer-events-none opacity-50' : ''}`}
                  >
                    <input {...getInputProps()} disabled={loading} />
                    
                    <div className="p-6">
                      {uploadedFiles.length === 0 ? (
                        <div className="text-center space-y-3">
                          <div className="relative">
                            <PhotoIcon className="h-16 w-16 text-gray-400 mx-auto" />
                            <div className="absolute -bottom-1 -right-1 bg-indigo-100 rounded-full p-1">
                              <svg className="h-4 w-4 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                              </svg>
                            </div>
                          </div>
                          <div>
                            <p className="text-base font-medium text-gray-900">
                              {isDragActive ? '📁 Отпустите файлы здесь' : '📸 Добавьте изображения'}
                            </p>
                            <p className="text-sm text-gray-600 mt-1">
                              Перетащите или нажмите для выбора
                            </p>
                            <p className="text-xs text-gray-500 mt-2">
                              PNG, JPG, GIF • До 10MB каждый • Максимум 10 файлов
                            </p>
                          </div>
                        </div>
                      ) : (
                        <div className="text-center space-y-3">
                          <div className="relative">
                            <div className="flex justify-center -space-x-2">
                              <div className="bg-purple-100 rounded-full p-2 border-2 border-white">
                                <PhotoIcon className="h-6 w-6 text-purple-600" />
                              </div>
                              <div className="bg-purple-200 rounded-full p-2 border-2 border-white">
                                <PhotoIcon className="h-6 w-6 text-purple-700" />
                              </div>
                              <div className="bg-purple-300 rounded-full p-2 border-2 border-white">
                                <PhotoIcon className="h-6 w-6 text-purple-800" />
                              </div>
                            </div>
                            <div className="absolute -bottom-1 left-1/2 transform -translate-x-1/2 bg-green-100 rounded-full p-1">
                              <svg className="h-5 w-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                              </svg>
                            </div>
                          </div>
                          <div>
                            <p className="text-base font-medium text-purple-900">
                              {isDragActive ? '➕ Добавляем ещё файлы...' : `✅ ${uploadedFiles.length} файл${uploadedFiles.length > 1 ? (uploadedFiles.length < 5 ? 'а' : 'ов') : ''} готов${uploadedFiles.length > 1 ? 'о' : ''}`}
                            </p>
                            <p className="text-sm text-purple-700 mt-1">
                              {isDragActive ? 'Отпустите для добавления' : '➕ Добавить ещё файлы'}
                            </p>
                            <p className="text-xs text-purple-600 mt-2">
                              Можно загрузить до {10 - uploadedFiles.length} файлов дополнительно
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Enhanced File Preview Grid */}
                  {uploadedFiles.length > 0 && (
                    <div className="mt-6">
                      <div className="flex items-center justify-between mb-4">
                        <h4 className="text-sm font-semibold text-gray-800 flex items-center">
                          <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                          Загруженные файлы ({uploadedFiles.length})
                        </h4>
                        <button
                          onClick={() => {
                            setUploadedFiles([])
                            setUploadedFile(null)
                          }}
                          className="text-xs text-gray-500 hover:text-red-600 transition-colors"
                        >
                          🗑️ Очистить все
                        </button>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                        {uploadedFiles.map((file, index) => (
                          <div key={`${file.name}-${index}`} className="relative group bg-white rounded-lg border border-gray-200 p-4 hover:shadow-md transition-shadow">
                            <div className="flex items-start space-x-3">
                              <div className="flex-shrink-0">
                                <div className="w-10 h-10 bg-gradient-to-br from-blue-100 to-purple-100 rounded-lg flex items-center justify-center">
                                  <PhotoIcon className="h-6 w-6 text-blue-600" />
                                </div>
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium text-gray-900 truncate" title={file.name}>
                                  {file.name}
                                </p>
                                <div className="flex items-center space-x-2 mt-1">
                                  <span className="text-xs text-gray-500">
                                    {(file.size / 1024 / 1024).toFixed(2)} MB
                                  </span>
                                  <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800">
                                    ✓ Готов
                                  </span>
                                </div>
                              </div>
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation()
                                  removeFile(index)
                                }}
                                disabled={loading}
                                className="flex-shrink-0 w-6 h-6 rounded-full bg-red-100 text-red-600 hover:bg-red-200 disabled:opacity-50 flex items-center justify-center group-hover:visible invisible transition-all"
                              >
                                <svg className="h-3 w-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                                </svg>
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Action Button */}
              <div className="flex justify-end">
                <button
                  onClick={handleRecognizeEvents}
                  disabled={loading || (!textInput.trim() && uploadedFiles.length === 0)}
                  className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? (
                    <>
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Обработка...
                    </>
                  ) : (
                    <>
                      <DocumentArrowUpIcon className="h-5 w-5 mr-2" />
                      Распознать события
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="bg-white shadow-sm rounded-lg">
            <div className="px-6 py-8">
              <h1 className="text-2xl font-bold text-gray-900 mb-8">
                Найденные события ({recognizedEvents.length})
              </h1>

              {/* Error Display */}
              {error && (
                <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}

              <div className="space-y-6 mb-8">
                {/* Client Service Events Section */}
                {groupedEvents.client_service && groupedEvents.client_service.length > 0 && (
                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                      <div className="w-3 h-3 bg-blue-500 rounded-full mr-2"></div>
                      Работа с клиентами
                    </h3>
                    <div className="space-y-4 pl-5">
                      {groupPairedEvents(groupedEvents.client_service).map((group) => {
                        if (group.type === 'paired') {
                          const [firstEvent, secondEvent] = group.events
                          const isSelected = selectedEvents.includes(firstEvent.id) && selectedEvents.includes(secondEvent.id)
                          
                          return (
                            <div key={group.id} className="border-2 border-blue-200 rounded-lg bg-gradient-to-r from-blue-50 to-indigo-50 hover:shadow-md transition-all">
                              <div className="p-4">
                                <div className="flex items-start space-x-3">
                                  <input
                                    type="checkbox"
                                    id={`paired-${group.id}`}
                                    checked={isSelected}
                                    onChange={() => handleToggleEvent(firstEvent.id)}
                                    className="h-5 w-5 text-blue-600 focus:ring-blue-500 border-gray-300 rounded mt-1 scale-110"
                                    disabled={loading}
                                  />
                                  <div className="flex-1">
                                    <label htmlFor={`paired-${group.id}`} className="cursor-pointer">
                                      <div className="flex items-center mb-2">
                                        <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-blue-100 text-blue-800">
                                          🔄 Парное взаимодействие
                                        </span>
                                      </div>
                                      
                                      {/* First Event */}
                                      <div className="bg-white rounded-md p-3 mb-2 border-l-4 border-green-400">
                                        <div className="flex items-center">
                                          <span className="text-green-600 mr-2">▶️</span>
                                          <div>
                                            <div className="text-sm font-medium text-gray-900">
                                              {firstEvent.date} {firstEvent.time} - {firstEvent.description}
                                            </div>
                                            <div className="text-xs text-gray-500">Начало взаимодействия</div>
                                          </div>
                                        </div>
                                      </div>
                                      
                                      {/* Arrow */}
                                      <div className="flex justify-center my-1">
                                        <div className="text-blue-400">⬇️</div>
                                      </div>
                                      
                                      {/* Second Event */}
                                      <div className="bg-white rounded-md p-3 border-l-4 border-red-400">
                                        <div className="flex items-center">
                                          <span className="text-red-600 mr-2">⏹️</span>
                                          <div>
                                            <div className="text-sm font-medium text-gray-900">
                                              {secondEvent.date} {secondEvent.time} - {secondEvent.description}
                                            </div>
                                            <div className="text-xs text-gray-500">Завершение взаимодействия</div>
                                          </div>
                                        </div>
                                      </div>
                                      
                                      <div className="mt-3 p-2 bg-blue-100 rounded-md">
                                        <div className="text-xs text-blue-800 font-medium">
                                          🎬 Видео: Полное взаимодействие ({firstEvent.time} - {secondEvent.time})
                                        </div>
                                        <div className="text-xs text-blue-600 mt-1">
                                          Будет создан один видеофрагмент, охватывающий всё взаимодействие с клиентом
                                        </div>
                                      </div>
                                    </label>
                                  </div>
                                </div>
                              </div>
                            </div>
                          )
                        } else {
                          // Single event
                          const event = group.events[0]
                          const isSelected = selectedEvents.includes(event.id)
                          
                          return (
                            <div 
                              key={event.id} 
                              className="flex items-start space-x-3 p-4 rounded-lg border border-blue-200 bg-blue-50 hover:shadow-sm transition-shadow"
                            >
                              <input
                                type="checkbox"
                                id={`event-${event.id}`}
                                checked={isSelected}
                                onChange={() => handleToggleEvent(event.id)}
                                className="h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded mt-1"
                                disabled={loading}
                              />
                              <div className="flex-1">
                                <label htmlFor={`event-${event.id}`} className="cursor-pointer">
                                  <div className="text-sm font-medium text-gray-900">
                                    {event.date} {event.time} - {event.description}
                                  </div>
                                  <div className="text-xs text-gray-600 mt-1">
                                    Видео: {getVideoDuration(event)}
                                  </div>
                                </label>
                              </div>
                            </div>
                          )
                        }
                      })}
                    </div>
                  </div>
                )}

                {/* General Events Section */}
                {groupedEvents.general && groupedEvents.general.length > 0 && (
                  <div>
                    <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                      <div className="w-3 h-3 bg-gray-500 rounded-full mr-2"></div>
                      Общие события ({groupedEvents.general.length})
                    </h3>
                    <div className="space-y-3 pl-5">
                      {groupedEvents.general.map((event) => (
                        <div 
                          key={event.id} 
                          className="flex items-start space-x-3 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                          <input
                            type="checkbox"
                            id={`event-${event.id}`}
                            checked={selectedEvents.includes(event.id)}
                            onChange={() => handleToggleEvent(event.id)}
                            className="h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded mt-1"
                            disabled={loading}
                          />
                          <div className="flex-1">
                            <label htmlFor={`event-${event.id}`} className="cursor-pointer">
                              <div className="text-sm font-medium text-gray-900">
                                {event.date} {event.time} - {event.description}
                              </div>
                              <div className="text-xs text-gray-500 mt-1">
                                Видео: {getVideoDuration(event)}
                              </div>
                            </label>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="flex justify-end space-x-3">
                <button
                  onClick={handleBack}
                  disabled={loading}
                  className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50"
                >
                  Назад
                </button>
                <button
                  onClick={handleCreateTask}
                  disabled={loading || selectedEvents.length === 0}
                  className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? (
                    <>
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Создание...
                    </>
                  ) : (
                    'Получить видео'
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default CreateTaskPage