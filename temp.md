# CORS Issue Resolution

## Problem
The frontend at `http://xn--b1afbjkuf2ade.xn--p1ai.website.yandexcloud.net` was getting CORS errors when trying to access the API:
```
Access to XMLHttpRequest at 'http://89.169.157.160:8000/api/auth/login' from origin 'http://xn--b1afbjkuf2ade.xn--p1ai.website.yandexcloud.net' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.
```

## Root Cause Analysis

The issue was **NOT** a CORS configuration problem. The CORS settings were correct, but CORS headers were missing because:

1. **500 Internal Server Error**: The API was returning 500 errors, which prevented CORS middleware from adding the proper headers
2. **Database Connection Failure**: The root cause was a malformed database connection string
3. **Special Characters in Password**: The database password `nvjtmG5H@p#EKCQAluner5NTgPZERyua` contained special characters (`@` and `#`) that broke URL parsing

## The Actual Error
```
sqlalchemy.exc.OperationalError: (psycopg2.OperationalError) could not translate host name "p#EKCQAluner5NTgPZERyua@db" to address: Name or service not known
```

The application was trying to connect to hostname `p#EKCQAluner5NTgPZERyua@db` instead of parsing the password correctly.

## Solution

**Step 1: URL-encode the database password**
```bash
python3 -c "import urllib.parse; print(urllib.parse.quote('nvjtmG5H@p#EKCQAluner5NTgPZERyua', safe=''))"
# Result: nvjtmG5H%40p%23EKCQAluner5NTgPZERyua
```

**Step 2: Override the DB_PASSWORD environment variable**
```bash
docker run -d --name wb-video-cutter_web_1 \
  --network wb-video-cutter_default \
  -p 8000:8000 \
  --env-file .env \
  -e 'DB_PASSWORD=nvjtmG5H%40p%23EKCQAluner5NTgPZERyua' \
  -e REDIS_URL=redis://redis:6379 \
  -v /opt/wb-video-cutter/backend:/app \
  wb-video-cutter_web:latest \
  uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Key Insights

1. **CORS headers only appear on successful responses**: When the server returns 500 errors, CORS middleware doesn't process the response
2. **Special characters in URLs must be encoded**: Characters like `@` and `#` have special meaning in URLs and must be percent-encoded
3. **Environment variable precedence**: The application was using individual DB_* variables to construct the connection string, not the DATABASE_URL
4. **Error masking**: The CORS error was masking the real database connection error

## Result

After fixing the database password encoding:
-  Database connection successful
-  API endpoints return proper responses  
-  CORS headers present in all responses
-  Frontend can authenticate successfully

## Files Modified

1. **config.py**: Added CORS origin to default list (backup solution)
2. **docker-compose.yml**: Added CORS_ORIGINS environment variable
3. **Production deployment**: Fixed DB_PASSWORD with URL encoding

## Prevention

For future deployments:
1. Always URL-encode passwords containing special characters
2. Test database connectivity before debugging CORS issues
3. Check application logs for 500 errors when CORS headers are missing
4. Use tools like `curl` to test API endpoints directly and isolate issues