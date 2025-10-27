const CACHE_NAME = 'classmate-v1.0';
const urlsToCache = [
  '/',
  '/static/style.css',
  '/all',
  '/add',
  '/login'
];

self.addEventListener('install', event => {
  console.log('Service Worker: Instalēts');
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('Service Worker: Cache faili');
        return cache.addAll(urlsToCache);
      })
  );
});

self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request)
      .then(response => {
        return response || fetch(event.request);
      })
  );
});

self.addEventListener('push', event => {
  console.log('Service Worker: Push saņemts');
  
  let data = {};
  try {
    data = event.data.json();
  } catch (e) {
    data = {
      title: 'Kontroldarbu atgādinājums',
      body: 'Jauns paziņojums'
    };
  }
  
  const title = data.title || 'Kontroldarbu atgādinājums';
  const body = data.body || 'Jauns paziņojums';
  
  const options = {
    body: body,
    icon: '/static/icon-192.png',
    badge: '/static/icon-192.png',
    vibrate: [100, 50, 100],
    data: {
      url: data.url || '/'
    }
  };
  
  event.waitUntil(
    self.registration.showNotification(title, options)
  );
});

self.addEventListener('notificationclick', event => {
  console.log('Service Worker: Notification klikšķis');
  event.notification.close();
  
  event.waitUntil(
    clients.openWindow(event.notification.data.url)
  );
});