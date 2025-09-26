import React from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  PlayIcon, 
  ClockIcon, 
  CloudIcon, 
  ShieldCheckIcon,
  CheckIcon,
  StarIcon,
  UsersIcon,
  CameraIcon,
  DocumentArrowDownIcon,
  CogIcon
} from '@heroicons/react/24/outline'

const LandingPage = () => {
  const fadeInUp = {
    initial: { y: 60, opacity: 0 },
    animate: { y: 0, opacity: 1 },
    transition: { duration: 0.6 }
  }

  const stagger = {
    animate: {
      transition: {
        staggerChildren: 0.1
      }
    }
  }

  return (
    <div className="min-h-screen bg-white">
      {/* Navigation */}
      <nav className="bg-white shadow-sm fixed w-full top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <CameraIcon className="h-8 w-8 text-primary-600" />
              <span className="ml-2 text-xl font-bold text-gray-900">ТикетовНЕТ</span>
            </div>
            <div className="hidden md:flex items-center space-x-8">
              <a href="#features" className="text-gray-700 hover:text-primary-600">Возможности</a>
              <a href="#how-it-works" className="text-gray-700 hover:text-primary-600">Как работает</a>
              <a href="#pricing" className="text-gray-700 hover:text-primary-600">Цены</a>
              <a href="#faq" className="text-gray-700 hover:text-primary-600">FAQ</a>
            </div>
            <div className="flex items-center space-x-4">
              <Link to="/login" className="text-gray-700 hover:text-primary-600">Войти</Link>
              <Link to="/register" className="btn btn-primary">Начать бесплатно</Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-24 pb-16 bg-gradient-to-br from-primary-50 to-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center"
            variants={stagger}
            initial="initial"
            animate="animate"
          >
            <motion.h1 
              variants={fadeInUp}
              className="text-4xl md:text-6xl font-bold text-gray-900 mb-6"
            >
              Автоматическая нарезка видео
              <span className="text-gradient block">без лишних усилий</span>
            </motion.h1>
            
            <motion.p 
              variants={fadeInUp}
              className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto"
            >
              Веб-сервис для управляющих ПВЗ Wildberries. Получайте видеофрагменты из системы видеонаблюдения автоматически — просто отправьте текст с временными метками.
            </motion.p>

            <motion.div 
              variants={fadeInUp}
              className="flex flex-col sm:flex-row gap-4 justify-center mb-12"
            >
              <Link to="/register" className="btn btn-primary btn-lg">
                <PlayIcon className="w-5 h-5 mr-2" />
                Попробовать бесплатно
              </Link>
              <a href="#how-it-works" className="btn btn-secondary btn-lg">
                Как это работает
              </a>
            </motion.div>

            {/* Initial Social Proof */}
            <motion.div 
              variants={fadeInUp}
              className="flex items-center justify-center space-x-8 text-sm text-gray-500"
            >
              <div className="flex items-center">
                <UsersIcon className="w-5 h-5 mr-2" />
                <span>50+ довольных клиентов</span>
              </div>
              <div className="flex items-center">
                <ClockIcon className="w-5 h-5 mr-2" />
                <span>1000+ часов сэкономлено</span>
              </div>
              <div className="flex items-center">
                <ShieldCheckIcon className="w-5 h-5 mr-2" />
                <span>100% безопасность данных</span>
              </div>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Problem/Solution Section */}
      <section className="py-16 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-2 gap-12 items-center">
            <motion.div
              initial={{ x: -50, opacity: 0 }}
              whileInView={{ x: 0, opacity: 1 }}
              transition={{ duration: 0.6 }}
              viewport={{ once: true }}
            >
              <h2 className="text-3xl font-bold text-gray-900 mb-6">
                Тратите часы на поиск нужного момента в записях?
              </h2>
              <div className="space-y-4 text-gray-600 mb-8">
                <p className="flex items-start">
                  <span className="w-2 h-2 bg-error-500 rounded-full mt-2 mr-3 flex-shrink-0"></span>
                  Ручной поиск событий в архиве видеозаписей занимает 2-3 часа
                </p>
                <p className="flex items-start">
                  <span className="w-2 h-2 bg-error-500 rounded-full mt-2 mr-3 flex-shrink-0"></span>
                  Сложность работы с интерфейсом системы видеонаблюдения
                </p>
                <p className="flex items-start">
                  <span className="w-2 h-2 bg-error-500 rounded-full mt-2 mr-3 flex-shrink-0"></span>
                  Необходимость вручную создавать и отправлять видеофрагменты
                </p>
                <p className="flex items-start">
                  <span className="w-2 h-2 bg-error-500 rounded-full mt-2 mr-3 flex-shrink-0"></span>
                  Риск ошибок при работе с чувствительными данными
                </p>
              </div>
            </motion.div>

            <motion.div
              initial={{ x: 50, opacity: 0 }}
              whileInView={{ x: 0, opacity: 1 }}
              transition={{ duration: 0.6 }}
              viewport={{ once: true }}
            >
              <h2 className="text-3xl font-bold text-gray-900 mb-6">
                Мы решаем эту проблему за вас
              </h2>
              <div className="space-y-4 text-gray-600 mb-8">
                <p className="flex items-start">
                  <CheckIcon className="w-5 h-5 text-success-500 mt-0.5 mr-3 flex-shrink-0" />
                  Автоматический поиск и нарезка видео за 2-3 минуты
                </p>
                <p className="flex items-start">
                  <CheckIcon className="w-5 h-5 text-success-500 mt-0.5 mr-3 flex-shrink-0" />
                  Простой интерфейс — достаточно вставить текст с временными метками
                </p>
                <p className="flex items-start">
                  <CheckIcon className="w-5 h-5 text-success-500 mt-0.5 mr-3 flex-shrink-0" />
                  Автоматическая загрузка готових файлов на Яндекс Диск
                </p>
                <p className="flex items-start">
                  <CheckIcon className="w-5 h-5 text-success-500 mt-0.5 mr-3 flex-shrink-0" />
                  Полная безопасность — вы не передаете свои пароли
                </p>
              </div>
              <div className="bg-success-50 border border-success-200 rounded-lg p-4">
                <p className="text-success-800 font-medium">
                  Экономьте до 95% времени на работе с видеозаписями!
                </p>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* How it Works Section */}
      <section id="how-it-works" className="py-16 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center mb-16"
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Как работает ТикетовНЕТ
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Простой процесс в 4 шага — от настройки до готового видео
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8">
            {[
              {
                step: "1",
                title: "Настройка доступа",
                description: "Предоставьте общий доступ к камерам на наш сервисный аккаунт в системе ipeye.ru",
                icon: CogIcon
              },
              {
                step: "2", 
                title: "Отправка данных",
                description: "Вставьте текст с временными метками или загрузите скриншот — наш ИИ найдет все события",
                icon: DocumentArrowDownIcon
              },
              {
                step: "3",
                title: "Автоматическая обработка", 
                description: "Робот автоматически заходит в систему, находит нужные моменты и вырезает видеофрагменты",
                icon: CameraIcon
              },
              {
                step: "4",
                title: "Готовый результат",
                description: "Получите ссылки на готовые видеофайлы, автоматически загруженные на ваш Яндекс Диск",
                icon: CloudIcon
              }
            ].map((item, index) => (
              <motion.div
                key={index}
                className="text-center"
                initial={{ y: 50, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                viewport={{ once: true }}
              >
                <div className="bg-primary-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
                  <item.icon className="w-8 h-8 text-primary-600" />
                </div>
                <div className="bg-primary-600 text-white w-8 h-8 rounded-full flex items-center justify-center mx-auto mb-4 text-sm font-bold">
                  {item.step}
                </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">{item.title}</h3>
                <p className="text-gray-600">{item.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-16 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center mb-16"
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Возможности сервиса
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Всё необходимое для эффективной работы с видеозаписями
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                title: "ИИ-распознавание событий",
                description: "Умный анализ текста и скриншотов для автоматического извлечения временных меток и событий",
                icon: "🤖"
              },
              {
                title: "Безопасная авторизация",
                description: "Вы не передаете свои пароли — используется система общего доступа к камерам",
                icon: "🔐"
              },
              {
                title: "Автоматическая нарезка",
                description: "Робот самостоятельно находит нужные моменты и создает двухминутные видеофрагменты",
                icon: "✂️"
              },
              {
                title: "Интеграция с Яндекс Диском",
                description: "Готовые видео автоматически загружаются в выбранную папку на вашем облачном диске",
                icon: "☁️"
              },
              {
                title: "Мгновенные уведомления",
                description: "Получайте оповещения о готовности файлов и статусе выполнения задач",
                icon: "🔔"
              },
              {
                title: "История задач",
                description: "Полный контроль над всеми запросами и возможность повторной загрузки файлов",
                icon: "📋"
              }
            ].map((feature, index) => (
              <motion.div
                key={index}
                className="card hover:shadow-md transition-shadow duration-200"
                initial={{ y: 50, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                viewport={{ once: true }}
              >
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">{feature.title}</h3>
                <p className="text-gray-600">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Social Proof Section */}
      <section className="py-16 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center mb-16"
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Что говорят наши клиенты
            </h2>
            <p className="text-xl text-gray-600">
              Реальные отзывы управляющих ПВЗ Wildberries
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                name: "Анна Петрова",
                role: "Управляющая ПВЗ, Москва",
                content: "Раньше на поиск нужного момента в записях уходило по 2-3 часа. Теперь получаю готовые видео за 5 минут. Просто волшебство!",
                rating: 5
              },
              {
                name: "Дмитрий Козлов", 
                role: "Управляющий ПВЗ, Санкт-Петербург",
                content: "Очень нравится что не нужно передавать пароли от камер. Безопасно и удобно. Рекомендую всем коллегам.",
                rating: 5
              },
              {
                name: "Елена Васильева",
                role: "Управляющая ПВЗ, Екатеринбург", 
                content: "Сервис сэкономил мне кучу времени и нервов. Теперь могу сосредоточиться на более важных задачах.",
                rating: 5
              }
            ].map((testimonial, index) => (
              <motion.div
                key={index}
                className="card"
                initial={{ y: 50, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                viewport={{ once: true }}
              >
                <div className="flex items-center mb-4">
                  {[...Array(testimonial.rating)].map((_, i) => (
                    <StarIcon key={i} className="w-5 h-5 text-yellow-400 fill-current" />
                  ))}
                </div>
                <p className="text-gray-600 mb-4 italic">"{testimonial.content}"</p>
                <div className="border-t pt-4">
                  <p className="font-semibold text-gray-900">{testimonial.name}</p>
                  <p className="text-sm text-gray-500">{testimonial.role}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section id="pricing" className="py-16 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center mb-16"
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Прозрачные и честные цены
            </h2>
            <p className="text-xl text-gray-600">
              Выберите подходящий тариф для вашего ПВЗ
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {[
              {
                name: "Старт",
                price: "999",
                period: "мес",
                description: "Для небольших ПВЗ",
                features: [
                  "До 50 видеофрагментов в месяц",
                  "Базовые уведомления",
                  "История задач 30 дней",
                  "Email поддержка"
                ],
                popular: false
              },
              {
                name: "Профи",
                price: "1999", 
                period: "мес",
                description: "Оптимально для большинства ПВЗ",
                features: [
                  "До 200 видеофрагментов в месяц",
                  "Приоритетная обработка",
                  "История задач 90 дней",
                  "Телефонная поддержка",
                  "Уведомления в Telegram"
                ],
                popular: true
              },
              {
                name: "Бизнес",
                price: "3999",
                period: "мес", 
                description: "Для крупных ПВЗ и сетей",
                features: [
                  "Неограниченное количество видео",
                  "Мгновенная обработка",
                  "Безлимитная история",
                  "Персональный менеджер",
                  "API доступ",
                  "Белая этикетка"
                ],
                popular: false
              }
            ].map((plan, index) => (
              <motion.div
                key={index}
                className={`card relative ${plan.popular ? 'ring-2 ring-primary-600 shadow-lg' : ''}`}
                initial={{ y: 50, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                viewport={{ once: true }}
              >
                {plan.popular && (
                  <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                    <span className="bg-primary-600 text-white px-3 py-1 rounded-full text-sm font-medium">
                      Популярный
                    </span>
                  </div>
                )}
                
                <div className="text-center">
                  <h3 className="text-xl font-semibold text-gray-900 mb-2">{plan.name}</h3>
                  <p className="text-gray-600 mb-4">{plan.description}</p>
                  
                  <div className="mb-6">
                    <span className="text-4xl font-bold text-gray-900">{plan.price}</span>
                    <span className="text-gray-600 ml-1">₽/{plan.period}</span>
                  </div>

                  <ul className="space-y-3 mb-8">
                    {plan.features.map((feature, i) => (
                      <li key={i} className="flex items-center text-sm text-gray-600">
                        <CheckIcon className="w-4 h-4 text-success-500 mr-2 flex-shrink-0" />
                        {feature}
                      </li>
                    ))}
                  </ul>

                  <Link 
                    to="/register" 
                    className={`btn w-full ${plan.popular ? 'btn-primary' : 'btn-secondary'}`}
                  >
                    Начать работу
                  </Link>
                </div>
              </motion.div>
            ))}
          </div>

          <div className="text-center mt-8">
            <p className="text-gray-600">
              🎯 Бесплатный период 14 дней для всех тарифов • 💳 Без привязки карты
            </p>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section id="faq" className="py-16 bg-white">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div 
            className="text-center mb-16"
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Часто задаваемые вопросы
            </h2>
            <p className="text-xl text-gray-600">
              Ответы на самые популярные вопросы о сервисе
            </p>
          </motion.div>

          <div className="space-y-6">
            {[
              {
                question: "Безопасно ли предоставлять доступ к камерам?",
                answer: "Да, абсолютно безопасно. Вы не передаете нам свои логин и пароль. Вместо этого через систему ipeye.ru вы предоставляете 'общий доступ' к своим камерам на наш сервисный аккаунт. Этот доступ можно отозвать в любой момент."
              },
              {
                question: "Как быстро обрабатываются запросы?",
                answer: "Обычно обработка занимает 2-5 минут в зависимости от количества запрашиваемых видеофрагментов. Пользователи тарифа 'Профи' получают приоритетную обработку, а 'Бизнес' — мгновенную."
              },
              {
                question: "Какие форматы данных поддерживаются?",
                answer: "Вы можете отправить обычный текст с временными метками или загрузить скриншот. Наш ИИ автоматически найдет все события с указанием времени и предложит выбрать нужные для создания видео."
              },
              {
                question: "Куда сохраняются готовые видеофайлы?",
                answer: "Все видео автоматически загружаются в выбранную вами папку на Яндекс Диске. Вы получаете прямые ссылки на файлы и можете скачать их в любое время."
              },
              {
                question: "Можно ли отменить подписку?",
                answer: "Конечно! Вы можете отменить подписку в любое время в настройках аккаунта. При этом доступ к сервису сохранится до конца оплаченного периода."
              },
              {
                question: "Есть ли техническая поддержка?",
                answer: "Да, мы предоставляем поддержку по email для всех тарифов, телефонную поддержку для 'Профи' и персонального менеджера для 'Бизнес'. Время ответа — до 4 часов в рабочее время."
              }
            ].map((faq, index) => (
              <motion.div
                key={index}
                className="card"
                initial={{ y: 30, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, delay: index * 0.1 }}
                viewport={{ once: true }}
              >
                <h3 className="text-lg font-semibold text-gray-900 mb-3">{faq.question}</h3>
                <p className="text-gray-600">{faq.answer}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA Section */}
      <section className="py-16 bg-primary-600">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <motion.div
            initial={{ y: 50, opacity: 0 }}
            whileInView={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.6 }}
            viewport={{ once: true }}
          >
            <h2 className="text-3xl font-bold text-white mb-6">
              Готовы автоматизировать работу с видео?
            </h2>
            <p className="text-xl text-primary-100 mb-8 max-w-2xl mx-auto">
              Присоединяйтесь к управляющим ПВЗ, которые уже экономят часы времени каждый день. Начните бесплатно прямо сейчас!
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link to="/register" className="btn bg-white text-primary-600 hover:bg-gray-50 btn-lg">
                <PlayIcon className="w-5 h-5 mr-2" />
                Начать бесплатный период
              </Link>
              <a href="#how-it-works" className="btn border-white text-white hover:bg-white hover:text-primary-600 btn-lg">
                Узнать больше
              </a>
            </div>

            <p className="text-primary-200 text-sm mt-6">
              ✅ 14 дней бесплатно • ✅ Без привязки карты • ✅ Начните за 2 минуты
            </p>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-300 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-4 gap-8">
            <div>
              <div className="flex items-center mb-4">
                <CameraIcon className="h-8 w-8 text-primary-600" />
                <span className="ml-2 text-xl font-bold text-white">ТикетовНЕТ</span>
              </div>
              <p className="text-gray-400">
                Автоматизируем работу с видеозаписями для управляющих ПВЗ Wildberries
              </p>
            </div>
            
            <div>
              <h3 className="font-semibold text-white mb-4">Продукт</h3>
              <ul className="space-y-2">
                <li><a href="#features" className="hover:text-white">Возможности</a></li>
                <li><a href="#pricing" className="hover:text-white">Цены</a></li>
                <li><a href="#how-it-works" className="hover:text-white">Как работает</a></li>
              </ul>
            </div>
            
            <div>
              <h3 className="font-semibold text-white mb-4">Поддержка</h3>
              <ul className="space-y-2">
                <li><a href="#faq" className="hover:text-white">FAQ</a></li>
                <li><a href="mailto:support@tikectovnet.ru" className="hover:text-white">Техподдержка</a></li>
                <li><a href="/terms" className="hover:text-white">Условия использования</a></li>
              </ul>
            </div>
            
            <div>
              <h3 className="font-semibold text-white mb-4">Контакты</h3>
              <ul className="space-y-2">
                <li>Email: support@тикетовнет.рф</li>
                <li>Телефон: +7 (499) 123-45-67</li>
                <li>Работаем: пн-пт, 9:00-18:00 МСК</li>
              </ul>
            </div>
          </div>
          
          <div className="border-t border-gray-800 mt-8 pt-8 text-center">
            <p>&copy; 2025 ТикетовНЕТ. Все права защищены.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default LandingPage