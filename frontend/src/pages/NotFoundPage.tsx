import React from 'react'
import { Link } from 'react-router-dom'
import { ExclamationTriangleIcon, HomeIcon } from '@heroicons/react/24/outline'

const NotFoundPage = () => {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="text-center">
          <ExclamationTriangleIcon className="mx-auto h-24 w-24 text-gray-400" />
          <h1 className="mt-6 text-6xl font-bold text-gray-900">404</h1>
          <h2 className="mt-4 text-3xl font-bold text-gray-900">
            Страница не найдена
          </h2>
          <p className="mt-4 text-lg text-gray-600">
            К сожалению, страница, которую вы ищете, не существует.
          </p>
        </div>

        <div className="mt-8 text-center">
          <Link 
            to="/" 
            className="btn btn-primary inline-flex items-center"
          >
            <HomeIcon className="h-5 w-5 mr-2" />
            Вернуться на главную
          </Link>
        </div>

        <div className="mt-8 text-center">
          <p className="text-sm text-gray-500">
            Если вы считаете, что это ошибка, пожалуйста{' '}
            <a 
              href="mailto:support@тикетовнет.рф" 
              className="text-primary-600 hover:text-primary-500 font-medium"
            >
              свяжитесь с нами
            </a>
          </p>
        </div>
      </div>
    </div>
  )
}

export default NotFoundPage