# ✅ Pre-Demo Checklist - Digital Employees MVP
## قائمة التحقق قبل العرض التوضيحي

**Demo Date:** _____________  
**Demo Time:** _____________  
**Presenter:** _____________  
**Audience:** _____________

---

## 📋 1. Environment Setup (1 Day Before)

### Infrastructure
- [ ] **Server Running:** Docker containers healthy (all green)
  ```bash
  docker-compose ps  # All services "Up (healthy)"
  ```
- [ ] **Database Loaded:** 289 municipalities + demo alerts
  ```bash
  docker-compose exec postgres psql -U digital -d digital_employees -c "SELECT COUNT(*) FROM municipalities;"
  # Expected: 289
  ```
- [ ] **Network Stable:** Internet connection tested (>10 Mbps)
- [ ] **Backup Ready:** Database backup created (в случае rollback)
  ```bash
  docker-compose exec postgres pg_dump -U digital digital_employees > backup_$(date +%Y%m%d).sql
  ```

### Access & Credentials
- [ ] **Demo URL Accessible:** http://localhost (or demo server IP)
- [ ] **Login Credentials Ready:**
  - Username: `demo@example.com`
  - Password: `demo123` (or as configured)
- [ ] **Demo Controls Enabled:**
  ```javascript
  localStorage.setItem('enable-demo-controls', 'true')
  ```

### Browser Setup
- [ ] **Browser:** Latest Chrome/Firefox (Arabic RTL tested)
- [ ] **Extensions Disabled:** Ad blockers, privacy tools (may block API calls)
- [ ] **Developer Tools Closed:** F12 console hidden (professional appearance)
- [ ] **Zoom Level:** 100% (Ctrl+0 to reset)
- [ ] **Clear Cache:** Ctrl+Shift+Delete (avoid old cached data)

---

## 📋 2. Content & Data Verification (Morning of Demo)

### Default Scenario (Al-Khobar Fire)
- [ ] **MapViewPage:**
  - [ ] Red marker appears at Al-Khobar coordinates (26.2928°N, 50.2081°E)
  - [ ] Alert severity: "حرج" (Critical)
  - [ ] Time: "27 فبراير 2026، 3:45 مساءً"
  - [ ] Click marker → Popup shows details + "الاعتراف" button
- [ ] **ExecutiveDashboardPage:**
  - [ ] 3 health scores displayed (Operational: 76%, Financial: 58%, Strategic: 82%)
  - [ ] 2 pending actions visible (Fire Emergency + Resource Allocation)
  - [ ] Click "الموافقة" → Toast notification (green) appears
- [ ] **MinistryDashboardPage:**
  - [ ] EntityRankingTable shows 12 municipalities
  - [ ] Top 3 highlighted (Riyadh 100%, Jeddah 98%, Dammam 95%)
  - [ ] Click row → Ministry detail card expands

### Scenario Switching
- [ ] **Normal Day Scenario:**
  - [ ] Click Demo Controls → Select "✅ يوم عادي"
  - [ ] Toast notification confirms switch
  - [ ] MapViewPage shows NO critical alerts (only routine markers)
- [ ] **Multi-Crisis Scenario:**
  - [ ] Select "⚠️ أزمة متعددة"
  - [ ] MapViewPage shows 3 markers (fire + flood + power outage)
  - [ ] Executive dashboard shows higher urgency actions

### Time Travel
- [ ] Set date to **2026-02-27 15:45** (fire start time)
- [ ] Verify alerts timestamp matches
- [ ] Set to 1 hour later → Verify updated data

---

## 📋 3. UX & Visual Polish (2 Hours Before)

### Error Handling
- [ ] **Network Test:**
  - [ ] Disconnect internet → Red banner appears ("لا يوجد اتصال")
  - [ ] Reconnect → Green banner appears ("تم استعادة الاتصال"), auto-hides after 3s
- [ ] **Loading States:**
  - [ ] Refresh page → LoadingSpinner appears briefly
  - [ ] MapViewPage loads → Skeleton shimmer effect visible
- [ ] **Empty States:**
  - [ ] Set to "Normal Day" scenario → NoAlertsFound shows (positive message)
  - [ ] Test search with no results → NoSearchResults appears

### Toast Notifications
- [ ] **Success Toast:**
  - [ ] Approve action → Green toast with ✅ CheckCircle icon
  - [ ] Message: "تم تنفيذ الإجراء بنجاح"
  - [ ] Description shows action ID
  - [ ] Auto-dismisses after 5s
- [ ] **Error Toast:**
  - [ ] (Simulate error if possible) → Red toast with ❌ XCircle icon
- [ ] **Info Toast:**
  - [ ] Switch scenario → Blue toast confirms change

### Animations
- [ ] **Smooth Transitions:**
  - [ ] Open Demo Controls → Panel slides up (0.3s)
  - [ ] Toast appears → Slides in from left (0.3s)
  - [ ] Cards load → Fade-in effect (0.5s)
- [ ] **No Lag:** All interactions feel instant (<400ms)

### Arabic/RTL Consistency
- [ ] All text right-aligned
- [ ] Dates formatted Arabic style ("27 فبراير 2026")
- [ ] Numbers use Western numerals (not Arabic numerals like ١٢٣)
- [ ] Icons positioned correctly (left side for actions)

---

## 📋 4. Demo Flow Rehearsal (1 Hour Before)

### Act 1: Login & Overview (2 min)
- [ ] **Start:** Navigate to http://localhost
- [ ] **Login:** Enter credentials, click "تسجيل الدخول"
- [ ] **Landing:** ExecutiveDashboardPage loads (default route)
- [ ] **Narration:** "This is the executive dashboard showing real-time municipal health scores..."

### Act 2: Map View - Fire Scenario (3 min)
- [ ] **Navigate:** Click "Map View" in sidebar (or top nav)
- [ ] **Show Map:** Point to red marker in Al-Khobar
- [ ] **Click Marker:** Popup opens with fire details
- [ ] **Narration:** "Here's a critical fire alert in Al-Khobar, detected 15 minutes ago..."
- [ ] **Action:** Click "الاعتراف" button
- [ ] **Result:** Green toast appears, marker updates (acknowledged)

### Act 3: Executive Dashboard - Decision Making (3 min)
- [ ] **Navigate:** Back to Executive Dashboard
- [ ] **Show Health Scores:** Point to 3 cards (Operational 76%, Financial 58%, Strategic 82%)
- [ ] **Narration:** "Operational health dropped due to the fire..."
- [ ] **Show Actions:** Scroll to pending actions section
- [ ] **Approve Action:** Click "الموافقة" on "Fire Emergency Response"
- [ ] **Select Option:** Choose "Deploy Fire Brigade + Medical Units"
- [ ] **Result:** Success toast, action moves to "Executed" section

### Act 4: Ministry Dashboard - Performance Tracking (2 min)
- [ ] **Navigate:** Click "Ministry Dashboard"
- [ ] **Show Rankings:** Point to top municipalities (Riyadh 100%, Jeddah 98%)
- [ ] **Click Row:** Expand Riyadh details (KPIs, citizen satisfaction)
- [ ] **Narration:** "Riyadh maintains 100% operational excellence despite regional challenges..."

### Act 5: Demo Controls - Scenario Switching (2 min)
- [ ] **Open Panel:** Click purple Demo Controls button (⚙️ bottom-left)
- [ ] **Show Scenarios:** Point to 3 cards (Normal, Fire, Multi-Crisis)
- [ ] **Switch:** Click "⚠️ أزمة متعددة" (Multi-Crisis)
- [ ] **Result:** Toast confirms, map reloads with 3 alerts
- [ ] **Narration:** "We can simulate multiple simultaneous emergencies..."
- [ ] **Show Map:** 3 markers now visible (fire + flood + power outage)

### Act 6: Time Travel (1 min)
- [ ] **Open Panel:** Demo Controls (if closed)
- [ ] **Set Time:** Enter "2026-02-27 16:45" (1 hour after fire)
- [ ] **Click Apply:** Toast confirms time change
- [ ] **Narration:** "System can show historical data or predict future scenarios..."

### Act 7: Reset & Questions (1 min)
- [ ] **Reset:** Click "إعادة تعيين" in Demo Controls (if needed for next session)
- [ ] **Close Panel:** Click backdrop or button
- [ ] **Open Floor:** "Any questions?"

**Total Demo Time:** ~14 minutes

---

## 📋 5. Technical Pre-Flight (30 Min Before)

### System Health
- [ ] **CPU Usage:** <50% (check `docker stats`)
- [ ] **Memory:** <2GB used (check `docker stats`)
- [ ] **Disk Space:** >5GB free (`df -h`)
- [ ] **Logs Clean:** No ERROR messages in last 10 minutes
  ```bash
  docker-compose logs --since=10m | grep ERROR
  # Expected: No output
  ```

### API Endpoints
- [ ] **Backend Health:** http://localhost:8000/health → 200 OK
  ```bash
  curl http://localhost:8000/health
  # {"status":"healthy","database":"connected"}
  ```
- [ ] **Frontend Health:** http://localhost/health → "healthy"
- [ ] **API Response Time:** <500ms
  ```bash
  time curl http://localhost:8000/api/executive/health
  # Should be <0.5s
  ```

### Browser Verification
- [ ] **No Console Errors:** F12 → Console tab → No red errors
- [ ] **No Network Failures:** F12 → Network tab → All requests 200 OK
- [ ] **Cookies Enabled:** Test login (cookies must work)
- [ ] **LocalStorage Working:** Check Demo Controls visibility

---

## 📋 6. Presentation Setup

### Hardware
- [ ] **Laptop Charged:** 100% battery (or plugged in)
- [ ] **Projector/Screen Working:** HDMI cable connected, display mirrored
- [ ] **Resolution:** 1920x1080 recommended (test before demo)
- [ ] **Audio:** Muted (no notification sounds during demo)

### Backup Plan
- [ ] **Screenshots Ready:** Key screens captured (in case of crash)
  - MapViewPage with fire alert
  - ExecutiveDashboardPage with health scores
  - MinistryDashboardPage with rankings
- [ ] **Video Recording:** Screen recording prepared (as last resort)
- [ ] **Offline Mode:** Demo data screenshot deck (PowerPoint fallback)

### Contingency
- [ ] **Backup Laptop:** Second device with demo running (hot standby)
- [ ] **Mobile Hotspot:** Alternative internet (if WiFi fails)
- [ ] **Docker Compose Down/Up:** Quick restart script ready
  ```bash
  docker-compose restart
  ```

---

## 📋 7. Post-Demo Tasks

### Immediate (Within 1 Hour)
- [ ] **Collect Feedback:** Note questions, feature requests, bugs
- [ ] **Reset Demo:** Clear localStorage, reload page for next session
  ```javascript
  localStorage.clear()
  location.reload()
  ```
- [ ] **Check Logs:** Review any errors during demo
  ```bash
  docker-compose logs > demo_logs_$(date +%Y%m%d_%H%M).log
  ```

### Documentation
- [ ] **Update Runbook:** Add any issues encountered + solutions
- [ ] **Screenshot Archive:** Save demo screenshots to `docs/demo_screenshots/`
- [ ] **Attendee List:** Record who attended, their roles

### Next Steps
- [ ] **Schedule Follow-Up:** Send summary email with demo link
- [ ] **Feature Prioritization:** Compile requested features for Phase 24
- [ ] **Demo Improvements:** Note what worked well, what needs polish

---

## ⚠️ Common Issues & Quick Fixes

| Issue | Quick Fix | Time |
|-------|----------|------|
| **White Screen** | Ctrl+Shift+R (hard refresh) | 5s |
| **Map Not Loading** | Check internet, restart backend | 30s |
| **Login Failed** | Verify credentials, clear cookies | 10s |
| **Slow Performance** | Close other apps, restart Docker | 2min |
| **Toast Not Appearing** | Check console errors, reload page | 10s |
| **Demo Controls Missing** | Set localStorage flag, reload | 15s |

---

## 📞 Emergency Contacts

| Role | Name | Contact |
|------|------|---------|
| **Tech Lead** | [Your Name] | [Phone/Email] |
| **Backup Presenter** | [Name] | [Phone/Email] |
| **IT Support** | [Name] | [Phone/Email] |

---

## 🎯 Success Criteria

Demo is considered successful if:
- ✅ All 3 main screens load without errors
- ✅ Scenario switching works (Fire → Normal → Crisis)
- ✅ Toast notifications appear and auto-dismiss
- ✅ Map markers clickable and show correct data
- ✅ No white screens or crashes during 15-min demo
- ✅ Arabic/RTL rendering correct throughout
- ✅ Audience engagement (questions, positive feedback)

---

**👤 Checked By:** ________________  
**📅 Date:** ________________  
**✅ Ready for Demo:** [ ] YES [ ] NO (if no, list blockers below)

**Blockers:**
1. _______________________________________
2. _______________________________________
3. _______________________________________

---

**🎬 Break a leg! You've got this! 🚀**

*For last-minute issues, run: `./check_health.sh` or contact tech lead*
