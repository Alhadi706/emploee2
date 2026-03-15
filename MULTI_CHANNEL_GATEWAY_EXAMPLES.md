# 📱 Multi-Channel Interaction Gateway - Documentation

**Created:** March 5, 2026  
**Purpose:** Enable citizen engagement across all major communication platforms  
**Status:** Production Ready ✅

---

## 🎯 Executive Summary

The Multi-Channel Interaction Gateway provides a **unified interface** for citizens and government officials to interact with Digital Government services through **6 different communication channels**:

| Channel | Use Case | Coverage | Priority |
|---------|----------|----------|----------|
| 📱 **Telegram** | Quick reports, notifications | High (Middle East) | HIGH |
| 💬 **WhatsApp** | Service requests, media sharing | Universal | CRITICAL |
| 🌐 **WebChat** | Official website inquiries | Government portals | HIGH |
| 📲 **Mobile App** | iOS/Android native apps | Tech-savvy citizens | MEDIUM |
| 📞 **Voice/IVR** | Phone reports, accessibility | Non-literate citizens | CRITICAL |
| 📩 **SMS** | Emergency alerts, confirmations | Universal (no internet) | HIGH |

**Key Benefits:**
- ✅ **Unified Message Format** - Single processing pipeline for all channels
- ✅ **Multi-Tenant Support** - Different municipalities, same infrastructure
- ✅ **Real-time Processing** - Immediate responses across all platforms
- ✅ **Rich Media Support** - Text, images, location, voice, documents
- ✅ **Session Management** - Continuous conversations with context
- ✅ **Audit Trail** - Complete message history and webhook logs

---

## 📊 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL PLATFORMS                           │
├──────────┬───────────┬──────────┬──────────┬──────────┬─────────┤
│ Telegram │ WhatsApp  │ WebChat  │  Mobile  │  Voice   │   SMS   │
│   Bot    │Cloud API  │WebSocket │ FCM/APNS │ Twilio   │ Twilio  │
└──────────┴───────────┴──────────┴──────────┴──────────┴─────────┘
     │           │           │          │          │          │
     │ Webhook   │ Webhook   │   HTTP   │  HTTP    │ TwiML    │  Webhook
     ▼           ▼           ▼          ▼          ▼          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CHANNELS ROUTER                              │
│  /api/v1/channels/{telegram|whatsapp|webchat|mobile|voice|sms} │
│  • Webhook verification                                         │
│  • Signature validation                                         │
│  • Request normalization                                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                 INTERACTION GATEWAY (Core)                      │
│  • Message normalization (platform → unified format)            │
│  • Channel registration & session management                    │
│  • Message routing to conversation engine                       │
│  • Response formatting (unified → platform format)              │
│  • Broadcast & batch operations                                 │
└─────────────────────────────────────────────────────────────────┘
            │                            │                    │
            ▼                            ▼                    ▼
    ┌───────────────┐          ┌──────────────┐      ┌──────────────┐
    │ Conversation  │          │  Event Bus   │      │   Database   │
    │    Engine     │          │  (Events)    │      │  (History)   │
    │ (NLU/Dialog)  │          │              │      │              │
    └───────────────┘          └──────────────┘      └──────────────┘
            │                            │                    │
            ▼                            ▼                    ▼
    ┌───────────────────────────────────────────────────────────────┐
    │    Government Operations | Early Warning | Infrastructure     │
    └───────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start Guide

### 1. Environment Configuration

Create `.env` file with platform credentials:

```bash
# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_WEBHOOK_SECRET=your_secret_token_here

# WhatsApp (Meta Cloud API)
WHATSAPP_PROVIDER=meta
WHATSAPP_API_KEY=EAAxxxxxxxxxxxxxxxxxxxxx
WHATSAPP_API_SECRET=your_app_secret
WHATSAPP_PHONE_NUMBER_ID=123456789012345

# WhatsApp (Twilio - Alternative)
# WHATSAPP_PROVIDER=twilio
# WHATSAPP_API_KEY=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# WHATSAPP_API_SECRET=your_auth_token
# WHATSAPP_PHONE_NUMBER=whatsapp:+14155238886

# WebChat
WEBCHAT_API_KEY=your_webchat_api_key

# Mobile Push Notifications
FCM_SERVER_KEY=AAAAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
APNS_KEY=path/to/apns_certificate.p8

# Voice & SMS (Twilio)
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+966512345678
SMS_PROVIDER=twilio
```

### 2. Database Schema Setup

```bash
# Apply schema
psql -U digital -d digital_employees -f backend/schema_multi_channel_gateway.sql

# Verify tables
psql -U digital -d digital_employees -c "\dt channel*"
```

### 3. Start the System

```bash
cd /home/alhadi/digital_employees/backend
python main.py
```

**Expected Output:**
```
✅ Multi-Channel Interaction Gateway (Telegram, WhatsApp, WebChat, Mobile, Voice, SMS) loaded
...
📱 [8/8] Initializing Multi-Channel Interaction Gateway...
  ✓ Gateway initialized
  ✓ Telegram adapter registered
  ✓ WhatsApp adapter registered (meta)
  ✓ WebChat adapter registered
  ✓ Mobile adapter registered (FCM/APNS)
  ✓ Voice adapter registered (Twilio)
  ✓ SMS adapter registered (twilio)
  ✓ Message handler registered
  ✓ Background tasks started
  ✅ Multi-Channel Interaction Gateway ready
```

---

## 📘 Platform Setup Guides

### 🔷 Telegram Bot Setup

**1. Create Bot via BotFather:**

```
1. Open Telegram and search for @BotFather
2. Send: /newbot
3. Choose bot name: "Riyadh Municipality Bot"
4. Choose username: "riyadh_municipality_bot"
5. Copy the API token
```

**2. Configure Webhook:**

```bash
# Set webhook URL
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-domain.sa/api/v1/channels/telegram/webhook",
    "secret_token": "your_secret_token_here",
    "allowed_updates": ["message", "edited_message", "callback_query"]
  }'

# Verify webhook
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getWebhookInfo"
```

**3. Test Bot:**

```
1. Open Telegram
2. Search for your bot username
3. Send: /start
4. Bot should respond with welcome message
```

---

### 🟢 WhatsApp Cloud API Setup (Meta)

**1. Create Meta App:**

```
1. Go to: https://developers.facebook.com/apps/
2. Click "Create App"
3. Choose "Business" type
4. Add "WhatsApp" product
5. Navigate to "WhatsApp > API Setup"
```

**2. Get Credentials:**

```javascript
// From Meta Business Suite
{
  "phone_number_id": "123456789012345",  // Phone Number ID
  "business_account_id": "987654321",     // WhatsApp Business Account ID
  "api_key": "EAAxxxxxxxxx",              // Access Token (Temporary)
  "api_secret": "your_app_secret"         // App Secret
}
```

**3. Configure Webhook:**

```bash
# Set webhook (Meta will verify immediately)
curl -X POST "https://graph.facebook.com/v18.0/<APP_ID>/subscriptions" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d "object=whatsapp_business_account" \
  -d "callback_url=https://your-domain.sa/api/v1/channels/whatsapp/webhook" \
  -d "verify_token=your_verify_token" \
  -d "fields=messages,message_status"
```

**4. Test WhatsApp:**

```
1. Send test message to your WhatsApp Business number
2. Check webhook logs
3. Verify response received
```

**Webhook Verification (GET request):**
```
GET /api/v1/channels/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=YOUR_TOKEN&hub.challenge=CHALLENGE
Response: CHALLENGE (plain text)
```

---

### 🌐 WebChat Widget Integration

**1. Add Widget to Website:**

```html
<!DOCTYPE html>
<html>
<head>
    <title>Riyadh Municipality Portal</title>
    <style>
        #chat-widget {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 350px;
            height: 500px;
            border: 1px solid #ccc;
            border-radius: 10px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            background: white;
            display: flex;
            flex-direction: column;
        }
        #chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 15px;
        }
        #chat-input {
            display: flex;
            padding: 10px;
            border-top: 1px solid #eee;
        }
        #chat-input input {
            flex: 1;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 20px;
        }
        #chat-input button {
            margin-left: 10px;
            padding: 10px 20px;
            background: #28a745;
            color: white;
            border: none;
            border-radius: 20px;
            cursor: pointer;
        }
        .message {
            margin-bottom: 10px;
            padding: 10px;
            border-radius: 10px;
        }
        .message.user {
            background: #e3f2fd;
            text-align: right;
        }
        .message.bot {
            background: #f5f5f5;
            text-align: left;
        }
    </style>
</head>
<body>
    <h1>Riyadh Municipality Services</h1>
    
    <!-- Chat Widget -->
    <div id="chat-widget">
        <div id="chat-messages"></div>
        <div id="chat-input">
            <input type="text" id="message-input" placeholder="اكتب رسالتك هنا..." />
            <button onclick="sendMessage()">إرسال</button>
        </div>
    </div>

    <script>
        const API_URL = 'https://your-domain.sa/api/v1/channels/webchat/message';
        const API_KEY = 'your_webchat_api_key';
        const sessionId = generateSessionId();

        function generateSessionId() {
            return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        }

        async function sendMessage() {
            const input = document.getElementById('message-input');
            const messageText = input.value.trim();
            if (!messageText) return;

            // Display user message
            displayMessage(messageText, 'user');
            input.value = '';

            // Send to backend
            try {
                const response = await fetch(API_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${API_KEY}`
                    },
                    body: JSON.stringify({
                        session_id: sessionId,
                        message_text: messageText,
                        message_type: 'text',
                        metadata: {
                            user_agent: navigator.userAgent,
                            page_url: window.location.href
                        }
                    })
                });

                const data = await response.json();
                
                // Display bot response
                if (data.message) {
                    displayMessage(data.message, 'bot');
                    
                    // Show quick replies if available
                    if (data.quick_replies && data.quick_replies.length > 0) {
                        displayQuickReplies(data.quick_replies);
                    }
                }
            } catch (error) {
                console.error('Chat error:', error);
                displayMessage('عذراً، حدث خطأ. يرجى المحاولة مرة أخرى.', 'bot');
            }
        }

        function displayMessage(text, sender) {
            const messagesDiv = document.getElementById('chat-messages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${sender}`;
            messageDiv.textContent = text;
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }

        function displayQuickReplies(replies) {
            const messagesDiv = document.getElementById('chat-messages');
            const repliesDiv = document.createElement('div');
            repliesDiv.style.display = 'flex';
            repliesDiv.style.gap = '10px';
            repliesDiv.style.marginTop = '10px';

            replies.forEach(reply => {
                const button = document.createElement('button');
                button.textContent = reply;
                button.style.padding = '8px 15px';
                button.style.border = '1px solid #28a745';
                button.style.borderRadius = '20px';
                button.style.background = 'white';
                button.style.cursor = 'pointer';
                button.onclick = () => {
                    document.getElementById('message-input').value = reply;
                    sendMessage();
                };
                repliesDiv.appendChild(button);
            });

            messagesDiv.appendChild(repliesDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }

        // Allow Enter key to send message
        document.getElementById('message-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });

        // Initial greeting
        displayMessage('مرحباً بك في بوابة أمانة الرياض. كيف يمكنني مساعدتك؟', 'bot');
    </script>
</body>
</html>
```

---

### 📱 Mobile App Integration (iOS/Android)

**1. iOS (Swift) - Firebase Cloud Messaging:**

```swift
import UIKit
import Firebase
import FirebaseMessaging

class ChatViewController: UIViewController {
    let API_URL = "https://your-domain.sa/api/v1/channels/mobile/message"
    let API_KEY = "your_mobile_api_key"
    var deviceToken: String?
    var userId: String?
    
    override func viewDidLoad() {
        super.viewDidLoad()
        
        // Register for push notifications
        registerForPushNotifications()
    }
    
    func registerForPushNotifications() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .badge, .sound]) { granted, error in
            guard granted else { return }
            
            DispatchQueue.main.async {
                UIApplication.shared.registerForRemoteNotifications()
            }
        }
        
        // Get FCM token
        Messaging.messaging().token { token, error in
            if let error = error {
                print("Error fetching FCM token: \(error)")
            } else if let token = token {
                self.deviceToken = token
                self.registerDevice(token: token)
            }
        }
    }
    
    func registerDevice(token: String) {
        guard let userId = self.userId else { return }
        
        let devicePayload: [String: Any] = [
            "user_id": userId,
            "device_id": UIDevice.current.identifierForVendor?.uuidString ?? "unknown",
            "device_type": "ios",
            "push_token": token,
            "app_version": Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.0",
            "os_version": UIDevice.current.systemVersion
        ]
        
        var request = URLRequest(url: URL(string: "\(API_URL.replacingOccurrences(of: "/message", with: "/register"))")!)
        request.httpMethod = "POST"
        request.setValue("Bearer \(API_KEY)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: devicePayload)
        
        URLSession.shared.dataTask(with: request) { data, response, error in
            if let error = error {
                print("Device registration error: \(error)")
            } else {
                print("Device registered successfully")
            }
        }.resume()
    }
    
    func sendMessage(text: String, location: CLLocation? = nil) {
        guard let userId = self.userId, let deviceToken = self.deviceToken else { return }
        
        var messagePayload: [String: Any] = [
            "user_id": userId,
            "message_text": text,
            "message_type": location != nil ? "location" : "text",
            "metadata": [
                "device_id": UIDevice.current.identifierForVendor?.uuidString ?? "unknown",
                "device_type": "ios",
                "push_token": deviceToken,
                "app_version": Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.0"
            ]
        ]
        
        if let location = location {
            messagePayload["attachments"] = [[
                "type": "location",
                "location": [
                    "latitude": location.coordinate.latitude,
                    "longitude": location.coordinate.longitude,
                    "accuracy": location.horizontalAccuracy
                ]
            ]]
        }
        
        var request = URLRequest(url: URL(string: API_URL)!)
        request.httpMethod = "POST"
        request.setValue("Bearer \(API_KEY)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: messagePayload)
        
        URLSession.shared.dataTask(with: request) { data, response, error in
            if let error = error {
                print("Message send error: \(error)")
                return
            }
            
            if let data = data,
               let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let message = json["message"] as? String {
                DispatchQueue.main.async {
                    self.displayBotResponse(message)
                }
            }
        }.resume()
    }
    
    func displayBotResponse(_ message: String) {
        // Display message in chat UI
        print("Bot: \(message)")
    }
}

// AppDelegate - Handle incoming push notifications
extension AppDelegate: UNUserNotificationCenterDelegate {
    func userNotificationCenter(_ center: UNUserNotificationCenter,
                                willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner, .sound, .badge])
    }
    
    func application(_ application: UIApplication,
                     didReceiveRemoteNotification userInfo: [AnyHashable : Any],
                     fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
        // Handle notification data
        if let messageText = userInfo["message"] as? String {
            print("Received message: \(messageText)")
        }
        
        completionHandler(.newData)
    }
}
```

**2. Android (Kotlin) - Firebase Cloud Messaging:**

```kotlin
import com.google.firebase.messaging.FirebaseMessaging
import okhttp3.*
import org.json.JSONObject
import java.io.IOException

class ChatActivity : AppCompatActivity() {
    private val API_URL = "https://your-domain.sa/api/v1/channels/mobile/message"
    private val API_KEY = "your_mobile_api_key"
    private var deviceToken: String? = null
    private var userId: String? = null
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        
        // Get FCM token
        FirebaseMessaging.getInstance().token.addOnCompleteListener { task ->
            if (task.isSuccessful) {
                deviceToken = task.result
                registerDevice(task.result)
            }
        }
    }
    
    private fun registerDevice(token: String) {
        val client = OkHttpClient()
        val json = JSONObject().apply {
            put("user_id", userId)
            put("device_id", getDeviceId())
            put("device_type", "android")
            put("push_token", token)
            put("app_version", BuildConfig.VERSION_NAME)
            put("os_version", Build.VERSION.RELEASE)
        }
        
        val request = Request.Builder()
            .url("${API_URL.replace("/message", "/register")}")
            .post(RequestBody.create(MediaType.parse("application/json"), json.toString()))
            .addHeader("Authorization", "Bearer $API_KEY")
            .build()
        
        client.newCall(request).enqueue(object : Callback {
            override fun onResponse(call: Call, response: Response) {
                println("Device registered successfully")
            }
            
            override fun onFailure(call: Call, e: IOException) {
                println("Device registration failed: ${e.message}")
            }
        })
    }
    
    private fun sendMessage(text: String, location: Location? = null) {
        val client = OkHttpClient()
        val json = JSONObject().apply {
            put("user_id", userId)
            put("message_text", text)
            put("message_type", if (location != null) "location" else "text")
            put("metadata", JSONObject().apply {
                put("device_id", getDeviceId())
                put("device_type", "android")
                put("push_token", deviceToken)
                put("app_version", BuildConfig.VERSION_NAME)
            })
            
            if (location != null) {
                put("attachments", JSONArray().apply {
                    put(JSONObject().apply {
                        put("type", "location")
                        put("location", JSONObject().apply {
                            put("latitude", location.latitude)
                            put("longitude", location.longitude)
                            put("accuracy", location.accuracy)
                        })
                    })
                })
            }
        }
        
        val request = Request.Builder()
            .url(API_URL)
            .post(RequestBody.create(MediaType.parse("application/json"), json.toString()))
            .addHeader("Authorization", "Bearer $API_KEY")
            .build()
        
        client.newCall(request).enqueue(object : Callback {
            override fun onResponse(call: Call, response: Response) {
                val responseJson = JSONObject(response.body()?.string() ?: "")
                val message = responseJson.optString("message", "")
                runOnUiThread {
                    displayBotResponse(message)
                }
            }
            
            override fun onFailure(call: Call, e: IOException) {
                println("Message send failed: ${e.message}")
            }
        })
    }
    
    private fun getDeviceId(): String {
        return Settings.Secure.getString(contentResolver, Settings.Secure.ANDROID_ID)
    }
    
    private fun displayBotResponse(message: String) {
        // Display in chat UI
        println("Bot: $message")
    }
}

// Firebase Messaging Service
class MyFirebaseMessagingService : FirebaseMessagingService() {
    override fun onMessageReceived(remoteMessage: RemoteMessage) {
        // Handle incoming message
        remoteMessage.notification?.let {
            showNotification(it.title ?: "رسالة جديدة", it.body ?: "")
        }
        
        remoteMessage.data.let { data ->
            val messageText = data["message"]
            println("Received message: $messageText")
        }
    }
    
    private fun showNotification(title: String, body: String) {
        val notificationBuilder = NotificationCompat.Builder(this, "default_channel")
            .setContentTitle(title)
            .setContentText(body)
            .setSmallIcon(R.drawable.ic_notification)
            .setAutoCancel(true)
        
        val notificationManager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        notificationManager.notify(0, notificationBuilder.build())
    }
}
```

---

### 📞 Voice/IVR Integration (Twilio)

**1. Configure Twilio Phone Number:**

```
1. Go to: https://console.twilio.com/
2. Buy a phone number in Saudi Arabia (+966)
3. Configure Voice webhook:
   - When a call comes in: Webhook
   - URL: https://your-domain.sa/api/v1/channels/voice/input
   - HTTP Method: POST
```

**2. TwiML Call Flow Example:**

Incoming call → System responds with TwiML:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="ar-SA" voice="Polly.Zeina">
        مرحباً بك في أمانة الرياض.
    </Say>
    <Gather input="speech dtmf" timeout="5" speechTimeout="auto" language="ar-SA" 
            action="/api/v1/channels/voice/input" method="POST">
        <Say language="ar-SA" voice="Polly.Zeina">
            اضغط واحد للبلاغات. اضغط اثنين للاستفسارات. اضغط ثلاثة للتحدث مع موظف.
        </Say>
    </Gather>
    <Say language="ar-SA" voice="Polly.Zeina">
        لم نتلق أي إدخال. شكراً لاتصالك.
    </Say>
</Response>
```

**3. Voice Flow Diagram:**

```
User Calls +966512345678
    ↓
System: "مرحباً بك في أمانة الرياض"
    ↓
System: "اضغط 1 للبلاغات، 2 للاستفسارات، 3 للموظف"
    ↓
User: Speaks "بلاغات" OR presses 1
    ↓
System: "من فضلك اشرح البلاغ"
    ↓
User: "هناك حفرة في طريق الملك فهد"
    ↓
System: Speech-to-text → "هناك حفرة في طريق الملك فهد"
    ↓
Conversation Engine processes → Extracts: type=pothole, location=King Fahd Road
    ↓
System: "تم استلام بلاغك. رقم البلاغ ١٢٣٤٥"
    ↓
Call ends
```

---

### 📩 SMS Integration (Twilio)

**1. Configure SMS Webhooks:**

```
1. Go to: https://console.twilio.com/
2. Select your phone number
3. Configure Messaging webhooks:
   - When a message comes in: Webhook
   - URL: https://your-domain.sa/api/v1/channels/sms/message
   - HTTP Method: POST
   
   - Delivery status callback: Webhook
   - URL: https://your-domain.sa/api/v1/channels/sms/status
   - HTTP Method: POST
```

**2. Send SMS Programmatically:**

```python
import requests

def send_sms_alert(phone_number: str, message: str):
    """Send SMS via gateway API"""
    response = requests.post(
        'http://localhost:8002/api/v1/channels/broadcast',
        headers={'Authorization': 'Bearer admin_token'},
        json={
            'tenant_id': 'riyadh_municipality',
            'channel_type': 'sms',
            'message': message,
            'recipients': [phone_number]
        }
    )
    return response.json()

# Example: Emergency alert
send_sms_alert(
    '+966501234567',
    'تحذير: عاصفة رملية متوقعة خلال الساعات القادمة. يرجى البقاء في المنزل.'
)
```

---

## 💬 Example Message Flows

### Example 1: Telegram - Pothole Report with Photo

**User Action:**
```
User sends message to @riyadh_municipality_bot:
- Text: "هناك حفرة كبيرة في طريق الملك فهد"
- Photo: [pothole_image.jpg]
- Location: 24.7136° N, 46.6753° E
```

**System Processing:**

1. **Webhook Receipt**
```json
POST /api/v1/channels/telegram/webhook
{
  "update_id": 123456789,
  "message": {
    "message_id": 567,
    "from": {
      "id": 987654321,
      "first_name": "أحمد",
      "username": "ahmad_citizen"
    },
    "chat": {
      "id": 987654321,
      "type": "private"
    },
    "date": 1709647200,
    "text": "هناك حفرة كبيرة في طريق الملك فهد",
    "photo": [
      {
        "file_id": "AgACAgIAAxkBAAIBXx...",
        "file_size": 45678,
        "width": 1280,
        "height": 720
      }
    ],
    "location": {
      "latitude": 24.7136,
      "longitude": 46.6753
    }
  }
}
```

2. **Message Normalization**
```python
NormalizedMessage(
    channel=ChannelType.TELEGRAM,
    tenant_id="riyadh_municipality",
    user_id="user_987654321",  # Looked up from external_user_id
    message_text="هناك حفرة كبيرة في طريق الملك فهد",
    message_type=MessageType.IMAGE,
    attachments=[
        {
            "type": "image",
            "url": "https://api.telegram.org/file/bot<token>/photos/file_321.jpg",
            "file_size": 45678
        },
        {
            "type": "location",
            "location": {
                "latitude": 24.7136,
                "longitude": 46.6753
            }
        }
    ],
    external_user_id="987654321",
    external_username="ahmad_citizen",
    timestamp=datetime(2026, 3, 5, 14, 20, 0)
)
```

3. **Conversation Engine Processing**
```python
# Intent Recognition: "report_pothole"
# Entities Extracted:
#   - issue_type: "pothole"
#   - severity: "large" (from "كبيرة")
#   - location: "King Fahd Road" (from NER)
#   - coordinates: (24.7136, 46.6753) (from attachment)
#   - photo_url: [image URL]

# Create work order in database
work_order_id = create_maintenance_work_order(
    type='pothole_repair',
    location=(24.7136, 46.6753),
    severity='high',
    description="هناك حفرة كبيرة في طريق الملك فهد",
    photo_urls=["https://..."],
    reporter_user_id="user_987654321",
    channel="telegram"
)
```

4. **Response Generation**
```python
NormalizedResponse(
    message_text=f"""
تم استلام بلاغك بنجاح ✅

📋 **رقم البلاغ:** {work_order_id}
📍 **الموقع:** طريق الملك فهد
🔧 **نوع البلاغ:** حفرة في الطريق
⏱️ **الأولوية:** عالية

سيتم فحص الموقع خلال 24 ساعة.
يمكنك متابعة حالة البلاغ عبر الرابط: 
https://riyadh.gov.sa/track/{work_order_id}

شكراً لمساهمتك في تحسين مدينتنا 🌟
    """,
    message_type=MessageType.TEXT,
    quick_replies=["متابعة البلاغ", "بلاغ جديد"],
    buttons=[
        {"text": "متابعة البلاغ", "callback_data": f"track_{work_order_id}"},
        {"text": "بلاغ جديد", "callback_data": "new_report"}
    ]
)
```

5. **Formatted Telegram Response**
```json
{
  "chat_id": 987654321,
  "text": "تم استلام بلاغك بنجاح ✅\n\n📋 **رقم البلاغ:** WO-2026-001234...",
  "parse_mode": "Markdown",
  "reply_markup": {
    "inline_keyboard": [
      [
        {"text": "متابعة البلاغ", "callback_data": "track_WO-2026-001234"},
        {"text": "بلاغ جديد", "callback_data": "new_report"}
      ]
    ]
  }
}
```

6. **Event Bus Publishing**
```python
event_bus.publish_event(
    event_type='work_order_created',
    entity_type='maintenance_work_order',
    entity_id=work_order_id,
    data={
        'channel': 'telegram',
        'severity': 'high',
        'location': (24.7136, 46.6753),
        'reporter': 'ahmad_citizen'
    }
)
```

**Result:** User receives confirmation message with tracking number and quick action buttons.

---

### Example 2: WhatsApp - Service Request Conversation

**Multi-Turn Conversation:**

```
User (WhatsApp): مرحباً، أريد طلب شهادة إتمام بناء

Bot: مرحباً! يسعدني مساعدتك في طلب شهادة إتمام البناء.
     من فضلك أرسل الآتي:
     1️⃣ رقم رخصة البناء
     2️⃣ صورة من الرخصة
     3️⃣ صور للمبنى المكتمل (4 صور على الأقل)

User: رخصة رقم 789456

Bot: شكراً! تم استلام رقم الرخصة: 789456 ✅
     الآن من فضلك أرسل صورة من الرخصة.

User: [Sends image: license_scan.jpg]

Bot: تم استلام صورة الرخصة ✅
     الآن أرسل صور المبنى المكتمل (4 صور على الأقل).
     يمكنك إرسال الصور واحدة تلو الأخرى.

User: [Sends 4 images]

Bot: ممتاز! تم استلام جميع المستندات المطلوبة ✅
     
     📋 **ملخص الطلب:**
     - رقم الرخصة: 789456
     - صورة الرخصة: 1 ✓
     - صور المبنى: 4 ✓
     
     يرجى إرسال موقعك الحالي لجدولة موعد المعاينة.

User: [Sends location: 24.7136° N, 46.6753° E]

Bot: شكراً! تم تسجيل طلبك بنجاح 🎉
     
     📋 **رقم الطلب:** REQ-2026-005678
     📍 **الموقع:** تم التحديد
     📅 **موعد المعاينة المتوقع:** 8 مارس 2026، 10:00 صباحاً
     💰 **الرسوم:** 500 ريال (الدفع عند المعاينة)
     
     سيتواصل معك المفتش قبل الموعد بيوم واحد.
     
     هل تريد المزيد من المساعدة؟
     
     [دفع الرسوم الآن] سيتم تأكيد موعد] [طلب جديد]

User: شكراً لكم

Bot: العفو! نسعد بخدمتك دائماً 🌟
     يمكنك التواصل معنا في أي وقت.
```

**System Actions:**

1. **Session Creation**
   - Session ID: `session_wa_20260305_142000`
   - Channel: WhatsApp
   - User: +966501234567
   - Context: Service request (building completion certificate)

2. **Multi-Step Form Collection**
   ```python
   session_context = {
       "intent": "building_completion_certificate",
       "current_step": 4,  # Completed
       "collected_data": {
           "license_number": "789456",
           "license_image_url": "https://...",
           "building_photos": ["https://...", "https://...", "https://...", "https://..."],
           "location": {"lat": 24.7136, "lng": 46.6753}
       }
   }
   ```

3. **Request Creation**
   ```sql
   INSERT INTO service_requests (
       request_id, tenant_id, user_id, request_type,
       license_number, attachments, location,
       status, created_via_channel
   ) VALUES (
       'REQ-2026-005678', 'riyadh_municipality', 'user_xxx',
       'building_completion_certificate',
       '789456',
       ARRAY['license_scan.jpg', 'photo1.jpg', 'photo2.jpg', 'photo3.jpg', 'photo4.jpg'],
       ST_Point(46.6753, 24.7136),
       'pending_inspection',
       'whatsapp'
   );
   ```

4. **Inspection Scheduling**
   ```python
   schedule_inspection(
       request_id='REQ-2026-005678',
       location=(24.7136, 46.6753),
       preferred_date='2026-03-08',
       inspector_auto_assign=True
   )
   ```

5. **Notification to Inspector**
   ```python
   send_sms_alert(
       '+966507654321',  # Inspector phone
       'طلب معاينة جديد: REQ-2026-005678\nالموقع: 24.7136, 46.6753\nالموعد: 8 مارس 2026، 10:00 ص'
   )
   ```

---

### Example 3: Voice/IVR - Elderly Citizen Report (Non-Literate)

**Call Flow:**

```
[User dials +966512345678]

System (Arabic TTS): "مرحباً بك في أمانة الرياض. للبلاغات اضغط واحد. للاستفسارات اضغط اثنين. للتحدث مع موظف اضغط ثلاثة."

User: [Presses 1]

System: "من فضلك اشرح البلاغ بعد سماع النغمة. لديك 60 ثانية."
        [Beep]

User: "السلام عليكم. أنا من حي الروضة. المصباح في شارعنا مكسور من أسبوع والشارع مظلم. هذا خطر على الأطفال."

System (STT Processing): 
    Raw text: "السلام عليكم أنا من حي الروضة المصباح في شارعنا مكسور من أسبوع والشارع مظلم هذا خطر على الأطفال"

System (NLU Processing):
    Intent: street_light_malfunction
    Entities:
      - location: "حي الروضة" (Al-Rawdah neighborhood)
      - issue: "مصباح مكسور" (broken street light)
      - duration: "أسبوع" (one week)
      - severity: "خطر على الأطفال" (danger to children) → HIGH

System (Address Lookup):
    Caller phone: +966509876543
    Registered address: Al-Rawdah, District 7, Street 12
    Coordinates: 24.7523° N, 46.7186° E

System (Work Order Creation):
    WO-2026-007890: Street light repair, HIGH priority

System (TTS Response): "شكراً لك. تم استلام بلاغك عن المصباح المكسور في حي الروضة. رقم البلاغ سبعة ثمانية تسعة صفر. سيتم إصلاح المصباح خلال 24 ساعة. شكراً لاتصالك. مع السلامة."

[Call ends]

System (SMS Follow-up):
    Sends SMS to +966509876543:
    "تم استلام بلاغك (رقم 7890) عن مصباح الشارع في حي الروضة. سيتم الإصلاح خلال 24 ساعة. شكراً لك."
```

**Accessibility Benefits:**
- ✅ No smartphone required
- ✅ No reading/writing required
- ✅ Natural speech in dialect
- ✅ Confirmation via SMS
- ✅ Automatic address lookup (no need to describe location precisely)

---

### Example 4: Mobile App - Emergency Alert Broadcasting

**Scenario:** Flash flood warning needs to be sent to all citizens in affected area.

**Admin Action:**

```python
import requests

# Admin sends broadcast via API
response = requests.post(
    'http://localhost:8002/api/v1/channels/broadcast',
    headers={'Authorization': 'Bearer admin_secret_token'},
    json={
        'tenant_id': 'riyadh_municipality',
        'channel_type': None,  # All channels
        'message': '''
⚠️ تحذير عاجل من الدفاع المدني

سيول متوقعة في المناطق التالية:
📍 حي النخيل
📍 حي الورود
📍 حي السلام

يرجى:
• تجنب الأودية والمناطق المنخفضة
• عدم القيادة في المياه
• البقاء في المنزل إن أمكن

للطوارئ: 911
        ''',
        'filter': {
            'location_radius': {
                'center': [24.7136, 46.6753],
                'radius_km': 10
            }
        }
    }
)

print(response.json())
```

**System Processing:**

1. **Query users in affected area:**
```sql
SELECT DISTINCT user_id, channel_type, external_user_id, push_token
FROM communication_channels
WHERE tenant_id = 'riyadh_municipality'
  AND channel_status = 'active'
  AND ST_Distance(
        ST_Transform(user_location, 4326),
        ST_Transform(ST_Point(46.6753, 24.7136), 4326)
      ) < 10000  -- 10 km radius
  AND last_activity > NOW() - INTERVAL '30 days';
```

2. **Results: 15,234 users**
   - Telegram: 5,678 users
   - WhatsApp: 6,543 users
   - Mobile App: 2,345 users
   - SMS: 668 users (fallback for users without app)

3. **Broadcast execution:**
```python
# Gateway processes in batches
for batch in chunks(users, batch_size=100):
    for user in batch:
        await gateway.send_message(
            channel_type=user.channel_type,
            recipient_id=user.external_user_id,
            response=emergency_message
        )
        # Rate limiting: 100ms delay between messages
        await asyncio.sleep(0.1)
```

4. **Mobile push notification:**
```json
{
  "to": "fcm_token_xyz...",
  "priority": "high",
  "notification": {
    "title": "⚠️ تحذير عاجل من الدفاع المدني",
    "body": "سيول متوقعة في منطقتك. انقر للمزيد.",
    "sound": "emergency_alert.mp3",
    "badge": 1,
    "android_channel_id": "emergency_alerts"
  },
  "data": {
    "type": "emergency_alert",
    "alert_id": "FLOOD-2026-001",
    "severity": "high",
    "message_full": "..."
  }
}
```

5. **Statistics tracking:**
```python
{
    "total_targeted": 15234,
    "sent": 15180,
    "failed": 54,
    "breakdown": {
        "telegram": {"sent": 5675, "failed": 3},
        "whatsapp": {"sent": 6540, "failed": 3},
        "mobile": {"sent": 2297, "failed": 48},
        "sms": {"sent": 668, "failed": 0}
    },
    "duration_seconds": 152.3
}
```

**User Experience:**

- **Telegram users:** Receive message with alert emoji, can immediately reply for help
- **WhatsApp users:** Receive message, can share with family groups
- **Mobile app users:** Receive push notification with sound, see in-app alert banner
- **SMS users:** Receive text message (no internet required)

---

### Example 5: WebChat - Project Status Inquiry

**Conversation:**

```
User (on Riyadh.gov.sa): ما هي حالة مشروع توسعة طريق الملك عبدالله؟

Bot: يسعدني مساعدتك! وجدت المعلومات التالية عن المشروع:

     📊 **مشروع توسعة طريق الملك عبدالله**
     
     📍 **الموقع:** من تقاطع طريق الخرج إلى طريق الدمام (12 كم)
     📅 **تاريخ البدء:** 15 يناير 2025
     📅 **الانتهاء المتوقع:** 30 يونيو 2026
     ⏳ **نسبة الإنجاز:** 42% ✓
     💰 **الميزانية:** 450 مليون ريال
     
     **آخر التحديثات (2 مارس 2026):**
     • تم الانتهاء من أعمال الحفر في القطاع الأول
     • جاري تركيب شبكة الصرف الصحي
     • تأخير بسيط (5 أيام) بسبب الأمطار
     
     [عرض على الخريطة] [اشتراك في التحديثات] [تفاصيل أكثر]

User: أريد الاشتراك في التحديثات

Bot: ممتاز! كيف تفضل استقبال التحديثات؟
     
     [WhatsApp] [Telegram] [البريد الإلكتروني] [SMS]

User: واتساب

Bot: من فضلك أرسل رقم الجوال للواتساب
     (مثال: +966501234567)

User: +966501234567

Bot: تم الاشتراك بنجاح! ✅
     
     ستصلك تحديثات أسبوعية عن مشروع توسعة طريق الملك عبدالله
     على رقم الواتساب: +966501234567
     
     يمكنك إلغاء الاشتراك في أي وقت بإرسال "إلغاء" عبر الواتساب.
     
     هل تحتاج مساعدة في شيء آخر؟

User: لا، شكراً

Bot: العفو! يسعدنا خدمتك دائماً.
     زُر موقعنا: Riyadh.gov.sa
     اتصل بنا: 19992
     
     نتمنى لك يوماً سعيداً! 🌟
```

**System Actions:**

1. **Project lookup:**
```sql
SELECT * FROM infrastructure_projects
WHERE project_name ILIKE '%طريق الملك عبدالله%'
  AND project_status != 'completed';
```

2. **Subscription creation:**
```sql
INSERT INTO project_subscriptions (
    user_id, project_id, channel_type,
    notification_frequency, contact_info
) VALUES (
    'user_webchat_session_xyz',
    'proj_12345',
    'whatsapp',
    'weekly',
    '+966501234567'
);
```

3. **Cross-channel registration:**
```python
# Register user's WhatsApp for future project updates
await gateway.send_message(
    channel_type=ChannelType.WHATSAPP,
    recipient_id='+966501234567',
    response=NormalizedResponse(
        message_text="مرحباً! تم تسجيلك لاستقبال تحديثات مشروع توسعة طريق الملك عبدالله. سترسل التحديثات أسبوعياً. للإلغاء أرسل 'إلغاء'.",
        message_type=MessageType.TEXT
    )
)
```

**Cross-Channel Benefits:**
- User starts on website (WebChat)
- Subscribes via WhatsApp (more convenient for mobile users)
- Receives weekly updates automatically
- Unified user profile across channels

---

## 📊 API Reference

### Webhook Endpoints

#### Telegram
```
POST /api/v1/channels/telegram/webhook
Headers:
  X-Telegram-Bot-Api-Secret-Token: <secret_token>
Body: Telegram Update JSON
```

#### WhatsApp
```
GET /api/v1/channels/whatsapp/webhook
Query Params: hub.mode, hub.verify_token, hub.challenge

POST /api/v1/channels/whatsapp/webhook
Headers:
  X-Hub-Signature-256: sha256=<signature>
Body: WhatsApp Webhook Event JSON
```

#### WebChat
```
POST /api/v1/channels/webchat/message
Headers:
  Authorization: Bearer <api_key>
Body:
{
  "session_id": "session_xxx",
  "message_text": "Hello",
  "message_type": "text",
  "metadata": {}
}
```

#### Mobile
```
POST /api/v1/channels/mobile/message
Headers:
  Authorization: Bearer <api_key>
Body:
{
  "user_id": "user_xxx",
  "message_text": "Hello",
  "message_type": "text",
  "metadata": {
    "device_id": "device_xxx",
    "push_token": "fcm_token_xxx"
  }
}
```

#### Voice
```
POST /api/v1/channels/voice/input
Content-Type: application/x-www-form-urlencoded
Body:
  CallSid=CAxxxx&
  From=+966501234567&
  SpeechResult=<transcribed_text>&
  Digits=<dtmf_digits>

Response: TwiML XML
```

#### SMS
```
POST /api/v1/channels/sms/message
Content-Type: application/x-www-form-urlencoded
Body:
  MessageSid=SMxxxx&
  From=+966501234567&
  Body=<message_text>
```

### Management Endpoints

#### Get Statistics
```
GET /api/v1/channels/statistics?tenant_id=<tenant>&channel_type=<type>&hours_back=24

Response:
{
  "status": "success",
  "statistics": {
    "telegram": {
      "active_channels": 5678,
      "messages_sent": 12345,
      "messages_received": 23456,
      "delivery_rate": 98.5
    },
    ...
  }
}
```

#### Active Sessions
```
GET /api/v1/channels/sessions/active?tenant_id=<tenant>

Response:
{
  "status": "success",
  "active_sessions": 234,
  "sessions": [
    {
      "session_id": "session_xxx",
      "channel_type": "telegram",
      "external_username": "ahmad",
      "last_message_at": "2026-03-05T14:30:00Z"
    },
    ...
  ]
}
```

#### Broadcast Message
```
POST /api/v1/channels/broadcast
Headers:
  Authorization: Bearer <admin_token>
Body:
{
  "tenant_id": "riyadh_municipality",
  "channel_type": "telegram",  // or null for all
  "message": "Important announcement",
  "filter": {
    "user_role": "citizen"
  }
}

Response:
{
  "status": "success",
  "broadcast_stats": {
    "sent": 5678,
    "failed": 12
  }
}
```

---

## 🔒 Security Best Practices

### 1. Webhook Verification

**Always verify webhook signatures:**

```python
# Telegram
signature = request.headers.get('X-Telegram-Bot-Api-Secret-Token')
if signature != TELEGRAM_WEBHOOK_SECRET:
    raise HTTPException(403, "Invalid signature")

# WhatsApp (Meta)
signature = request.headers.get('X-Hub-Signature-256')
expected_signature = hmac.new(
    WHATSAPP_API_SECRET.encode(),
    request.body,
    hashlib.sha256
).hexdigest()
if not hmac.compare_digest(f'sha256={expected_signature}', signature):
    raise HTTPException(403, "Invalid signature")

# Twilio (Voice/SMS)
from twilio.request_validator import RequestValidator
validator = RequestValidator(TWILIO_AUTH_TOKEN)
if not validator.validate(request.url, request.form, request.headers.get('X-Twilio-Signature')):
    raise HTTPException(403, "Invalid signature")
```

### 2. Rate Limiting

```python
# Implement rate limiting per channel/user
from fastapi_limiter.depends import RateLimiter

@router.post("/telegram/webhook", dependencies=[Depends(RateLimiter(times=100, seconds=60))])
async def telegram_webhook(...):
    ...
```

### 3. Input Validation

```python
# Sanitize all user input
from bleach import clean

def sanitize_message(text: str) -> str:
    # Remove HTML tags
    text = clean(text, tags=[], strip=True)
    # Limit length
    text = text[:5000]
    # Remove control characters
    text = ''.join(char for char in text if char.isprintable() or char.isspace())
    return text
```

### 4. Credentials Management

```bash
# Use environment variables
export TELEGRAM_BOT_TOKEN=$(cat /secrets/telegram_token)
export WHATSAPP_API_SECRET=$(cat /secrets/whatsapp_secret)

# Or use secrets management service (AWS Secrets Manager, Azure Key Vault, etc.)
```

### 5. HTTPS Only

```nginx
# Nginx configuration
server {
    listen 443 ssl http2;
    server_name your-domain.sa;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.sa/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.sa/privkey.pem;
    
    location /api/v1/channels/ {
        proxy_pass http://localhost:8002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name your-domain.sa;
    return 301 https://$host$request_uri;
}
```

---

## 📈 Monitoring & Metrics

### Key Metrics to Track

```sql
-- Message volume by channel (last 24 hours)
SELECT 
    channel_type,
    COUNT(*) as message_count,
    COUNT(*) FILTER (WHERE direction = 'inbound') as inbound,
    COUNT(*) FILTER (WHERE direction = 'outbound') as outbound
FROM channel_messages
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY channel_type;

-- Delivery success rate
SELECT 
    channel_type,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE delivery_status IN ('delivered', 'read')) as successful,
    ROUND(100.0 * COUNT(*) FILTER (WHERE delivery_status IN ('delivered', 'read')) / COUNT(*), 2) as success_rate
FROM channel_messages
WHERE direction = 'outbound'
  AND timestamp > NOW() - INTERVAL '7 days'
GROUP BY channel_type;

-- Average response time
SELECT 
    channel_type,
    AVG(processed_at - timestamp) as avg_response_time
FROM channel_messages
WHERE direction = 'inbound'
  AND processed_at IS NOT NULL
  AND timestamp > NOW() - INTERVAL '24 hours'
GROUP BY channel_type;

-- Active users by channel
SELECT 
    channel_type,
    COUNT(*) as active_users
FROM communication_channels
WHERE channel_status = 'active'
  AND last_activity > NOW() - INTERVAL '7 days'
GROUP BY channel_type;
```

### Dashboard Visualization

```python
from routers.monitoring_router import router

# Access monitoring dashboard
# http://localhost:8002/api/v1/monitoring/dashboard
```

---

## 🐛 Troubleshooting

### Common Issues

#### 1. Webhook not receiving messages

**Check:**
- ✅ Webhook URL is publicly accessible (use ngrok for testing)
- ✅ SSL certificate is valid
- ✅ Webhook is configured correctly on platform
- ✅ Signature verification is correct

**Debug:**
```bash
# Test Telegram webhook
curl -X GET "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"

# Expected response
{
  "result": {
    "url": "https://your-domain.sa/api/v1/channels/telegram/webhook",
    "has_custom_certificate": false,
    "pending_update_count": 0,
    "last_error_date": null
  }
}
```

#### 2. Messages not being normalized correctly

**Check logs:**
```bash
tail -f /var/log/digital_employees/channels.log | grep "normalize_inbound"
```

**Add debugging:**
```python
# In adapter normalize_inbound method
print(f"Raw message: {json.dumps(raw_message, indent=2, ensure_ascii=False)}")
```

#### 3. High message delivery failure rate

**Check database:**
```sql
SELECT 
    error_message,
    COUNT(*) as occurrences
FROM channel_messages
WHERE delivery_status = 'failed'
  AND timestamp > NOW() - INTERVAL '1 hour'
GROUP BY error_message
ORDER BY occurrences DESC;
```

**Common causes:**
- Invalid recipient phone number format
- Expired API credentials
- Rate limiting exceeded
- Network timeout

---

## 🎓 Best Practices

### 1. Message Design

**DO:**
- ✅ Keep messages concise (< 160 chars for SMS, < 300 for others)
- ✅ Use clear call-to-action buttons
- ✅ Provide reference numbers for tracking
- ✅ Use emojis sparingly (they work well in Arabic)
- ✅ Include opt-out instructions

**DON'T:**
- ❌ Send unsolicited marketing messages
- ❌ Use ALL CAPS (seems like shouting)
- ❌ Send too many messages in quick succession
- ❌ Assume user context (always identify yourself)

### 2. Multi-Language Support

```python
# Detect user language from metadata
user_language = message.metadata.get('language', 'ar')

responses = {
    'ar': 'تم استلام رسالتك بنجاح',
    'en': 'Your message has been received successfully'
}

response_text = responses.get(user_language, responses['ar'])
```

### 3. Session Management

```python
# Set reasonable session timeout
SESSION_TIMEOUT_HOURS = 24

# Close idle sessions regularly
await gateway.close_idle_sessions(hours=SESSION_TIMEOUT_HOURS)
```

### 4. Error Handling

```python
# Always provide fallback responses
try:
    response = await conversation_engine.process(message)
except Exception as e:
    logger.error(f"Processing error: {e}", exc_info=True)
    response = NormalizedResponse(
        message_text="عذراً، حدث خطأ مؤقت. يرجى المحاولة مرة أخرى.",
        message_type=MessageType.TEXT
    )
```

---

## 📚 Additional Resources

### Documentation Links

- **Telegram Bot API:** https://core.telegram.org/bots/api
- **WhatsApp Cloud API:** https://developers.facebook.com/docs/whatsapp/cloud-api
- **Twilio Docs:** https://www.twilio.com/docs
- **Firebase Cloud Messaging:** https://firebase.google.com/docs/cloud-messaging
- **Apple Push Notifications:** https://developer.apple.com/documentation/usernotifications

### Support

- **Technical Issues:** [email protected]
- **API Questions:** [email protected]
- **Emergency Hotline:** +966-11-XXXXX

---

## ✅ Checklist for Production Deployment

### Pre-Launch
- [ ] All platform credentials configured in environment variables
- [ ] SSL certificates installed and verified
- [ ] Webhooks configured on all platforms
- [ ] Database schema applied
- [ ] Test messages sent on all channels
- [ ] Rate limiting configured
- [ ] Error monitoring enabled (Sentry, etc.)
- [ ] Backup strategy implemented
- [ ] Load testing completed

### Post-Launch
- [ ] Monitor webhook logs for errors
- [ ] Track message delivery rates
- [ ] Review user feedback
- [ ] Optimize response messages
- [ ] Scale infrastructure as needed
- [ ] Regular security audits

---

**Last Updated:** March 5, 2026  
**Version:** 1.0.0  
**Maintained By:** Digital Government Infrastructure Team  
**License:** Proprietary - Riyadh Municipality

---

*"Connecting citizens to their government, one message at a time."* 🌟
