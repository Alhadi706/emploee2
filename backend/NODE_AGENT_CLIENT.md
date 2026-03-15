# 🌐 Distributed Storage Node Agent - Client Documentation

## Table of Contents
1. [Overview](#overview)
2. [System Requirements](#system-requirements)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Agent Operation](#agent-operation)
6. [Monitoring & Troubleshooting](#monitoring--troubleshooting)
7. [Security](#security)
8. [FAQ](#faq)

---

## Overview

The **Distributed Storage Node Agent** is a lightweight background service that runs on user devices to participate in the organization's decentralized backup network. The agent operates silently, using idle resources to store and sync encrypted file chunks.

### Key Features

✅ **Silent Background Operation**
- Runs during system idle time
- Minimal resource consumption
- No user interaction required

✅ **Automatic Device Discovery**
- Detects hardware specifications
- Classifies device capability
- Optimizes storage allocation

✅ **Intelligent Chunk Management**
- Syncs assigned chunks automatically
- Verifies data integrity (SHA-256)
- Repairs missing chunks from parity

✅ **Security & Privacy**
- AES-256 encryption for all data
- No access to plaintext content
- Secure key management

✅ **Administrator Control**
- Centralized device management
- Configurable storage limits
- Priority-based assignment

---

## System Requirements

### Minimum Requirements

| Component | Requirement |
|-----------|-------------|
| **Operating System** | Windows 10+, macOS 10.15+, Linux (Ubuntu 20.04+) |
| **CPU** | 1 core |
| **RAM** | 2 GB |
| **Disk Space** | 5 GB available |
| **Network** | Stable internet connection (1 Mbps+) |

### Recommended Requirements

| Component | Requirement |
|-----------|-------------|
| **Operating System** | Windows 11, macOS 13+, Linux (Ubuntu 22.04+) |
| **CPU** | 2+ cores |
| **RAM** | 4+ GB |
| **Disk Space** | 50+ GB available |
| **Network** | High-speed connection (10+ Mbps) |

### Device Classification

Based on detected specifications, devices are classified as:

**🔴 Weak Devices** (Client Nodes)
- CPU < 2 cores, RAM < 4GB, Disk < 50GB
- Maximum storage: 2 GB
- Minimal participation in network

**🟡 Normal Devices** (Storage Nodes)
- CPU 2-4 cores, RAM 4-16GB, Disk 50-500GB
- Maximum storage: Up to 50 GB (20% of free space)
- Active storage participation

**🟢 High-Capacity Devices** (Storage Nodes)
- CPU > 4 cores, RAM > 16GB, Disk > 500GB
- Maximum storage: Up to 500 GB (30% of free space)
- Preferred for chunk distribution

---

## Installation

### Windows Installation

#### Option 1: Installer (Recommended)

1. **Download the Agent Installer**
   ```
   https://platform.example.com/downloads/storage-agent-windows-installer.exe
   ```

2. **Run the Installer**
   - Double-click the `.exe` file
   - Follow the installation wizard
   - Select installation directory (default: `C:\Program Files\DistributedStorageAgent\`)

3. **Configure Credentials**
   - Enter your organization email
   - Enter provided authentication token
   - Select tenant organization

4. **Complete Installation**
   - Agent installs as Windows Service
   - Starts automatically on boot
   - Runs in system tray

#### Option 2: Manual Installation

```powershell
# Download agent
Invoke-WebRequest -Uri "https://platform.example.com/downloads/storage-agent-windows.zip" -OutFile "storage-agent.zip"

# Extract
Expand-Archive -Path "storage-agent.zip" -DestinationPath "C:\StorageAgent"

# Install service
cd C:\StorageAgent
.\install-service.ps1

# Start service
Start-Service -Name "DistributedStorageAgent"
```

---

### macOS Installation

#### Option 1: Package Installer (Recommended)

1. **Download the Agent Package**
   ```
   https://platform.example.com/downloads/storage-agent-macos.dmg
   ```

2. **Install Package**
   - Open the `.dmg` file
   - Drag "Storage Agent" to Applications
   - Launch "Storage Agent" from Applications

3. **Configure Agent**
   - Enter credentials when prompted
   - Grant required permissions (Full Disk Access in System Preferences > Security & Privacy)

4. **Enable Auto-Start**
   - Agent adds itself to Login Items
   - Runs automatically on login

#### Option 2: Homebrew Installation

```bash
# Add tap
brew tap organization/storage-agent

# Install agent
brew install storage-agent

# Start service
brew services start storage-agent
```

---

### Linux Installation

#### Ubuntu/Debian

```bash
# Download package
wget https://platform.example.com/downloads/storage-agent_amd64.deb

# Install
sudo dpkg -i storage-agent_amd64.deb

# Start service
sudo systemctl enable storage-agent
sudo systemctl start storage-agent

# Check status
sudo systemctl status storage-agent
```

#### RHEL/CentOS/Fedora

```bash
# Download package
wget https://platform.example.com/downloads/storage-agent.rpm

# Install
sudo rpm -ivh storage-agent.rpm

# Start service
sudo systemctl enable storage-agent
sudo systemctl start storage-agent
```

#### From Source

```bash
# Clone repository
git clone https://github.com/organization/distributed-storage-agent.git
cd distributed-storage-agent

# Install dependencies
pip3 install -r requirements.txt

# Configure
cp config.example.yaml config.yaml
nano config.yaml

# Install systemd service
sudo cp storage-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable storage-agent
sudo systemctl start storage-agent
```

---

## Configuration

### Configuration File Location

| OS | Configuration Path |
|----|-------------------|
| **Windows** | `C:\ProgramData\DistributedStorageAgent\config.yaml` |
| **macOS** | `/Library/Application Support/DistributedStorageAgent/config.yaml` |
| **Linux** | `/etc/storage-agent/config.yaml` |

### Configuration File Structure

```yaml
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DISTRIBUTED STORAGE NODE AGENT CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Server Connection
server:
  url: "https://platform.example.com/api/v1/storage"
  tenant_id: "your_organization_id"
  api_key: "your_api_key_here"
  verify_ssl: true
  timeout: 30  # seconds

# Node Configuration
node:
  user_id: "user@example.com"
  auto_detect: true  # Auto-detect device specifications
  enabled: true
  priority: 5  # 1-10, higher = more preferred
  
# Storage Configuration
storage:
  max_storage_gb: null  # null = auto-calculate based on available space
  storage_path: null  # null = use default system path
  chunk_cache_size_mb: 100  # Cache for frequently accessed chunks

# Sync Configuration
sync:
  enabled: true
  interval_seconds: 300  # Check for sync every 5 minutes
  max_concurrent_transfers: 3
  bandwidth_limit_mbps: null  # null = no limit
  sync_only_on_wifi: false  # Set true for mobile devices
  
# System Resource Limits
resources:
  max_cpu_percent: 25  # Maximum CPU usage
  max_ram_mb: 512  # Maximum RAM usage
  only_when_idle: true  # Only sync when system is idle
  idle_threshold_minutes: 5  # Consider system idle after 5 min
  
# Health & Monitoring
health:
  enable_health_checks: true
  health_check_interval_seconds: 60
  enable_metrics: true
  metrics_port: 9100  # Prometheus metrics endpoint
  
# Logging
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  log_file: "logs/storage-agent.log"
  max_log_size_mb: 10
  log_rotation_count: 5
  enable_syslog: false  # Send logs to syslog

# Advanced
advanced:
  enable_compression: true
  verify_chunks_on_sync: true
  auto_repair_corrupted: true
  parallel_verification: true
```

### Quick Configuration

**Minimal Configuration (Auto-Detect)**
```yaml
server:
  url: "https://platform.example.com/api/v1/storage"
  tenant_id: "riyadh_gov"
  api_key: "sk_abc123xyz789"

node:
  user_id: "user@example.com"
  auto_detect: true
```

**High-Capacity Node**
```yaml
server:
  url: "https://platform.example.com/api/v1/storage"
  tenant_id: "riyadh_gov"
  api_key: "sk_abc123xyz789"

node:
  user_id: "admin@example.com"
  priority: 9
  
storage:
  max_storage_gb: 200
  
resources:
  max_cpu_percent: 50
  only_when_idle: false
```

**Mobile Device / Laptop (Conservative)**
```yaml
server:
  url: "https://platform.example.com/api/v1/storage"
  tenant_id: "riyadh_gov"
  api_key: "sk_abc123xyz789"

node:
  user_id: "mobile@example.com"
  priority: 3
  
storage:
  max_storage_gb: 5
  
sync:
  sync_only_on_wifi: true
  bandwidth_limit_mbps: 5
  
resources:
  max_cpu_percent: 15
  only_when_idle: true
```

---

## Agent Operation

### Agent Lifecycle

```
┌──────────────┐
│   Startup    │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Register    │  ← Auto-detect device specs
│   Device     │  ← Calculate storage allocation
└──────┬───────┘  ← Classify node type
       │
       ▼
┌──────────────┐
│   Sync Loop  │  ← Check for assigned chunks
│              │  ← Download missing chunks
│              │  ← Verify chunk integrity
└──────┬───────┘  ← Repair corrupted chunks
       │
       ▼
┌──────────────┐
│  Heartbeat   │  ← Send health status every 60s
│              │  ← Update "last_seen" timestamp
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Cleanup    │  ← On shutdown, notify server
│   Shutdown   │  ← Mark node as offline
└──────────────┘
```

### Background Sync Process

The agent performs the following operations automatically:

**1. Chunk Assignment Check (Every 5 minutes)**
```
- Query server for assigned chunks
- Compare with local chunk inventory
- Download missing chunks
- Verify existing chunks
```

**2. Integrity Verification (Every 30 minutes)**
```
- Calculate SHA-256 hash for each chunk
- Compare with expected hash
- Flag mismatches for repair
```

**3. Self-Healing (On verification failure)**
```
- Request chunk from other nodes
- Reconstruct from parity if needed
- Re-encrypt and store locally
- Update server with success/failure
```

**4. Health Reporting (Every 60 seconds)**
```
- Send heartbeat to server
- Report storage utilization
- Report chunk count
- Report error count (if any)
```

### System Resource Management

The agent operates within strict resource limits:

**CPU Usage:**
- Maximum: 25% by default (configurable)
- Idle priority: Runs only when CPU < 20% usage
- Throttles during high system load

**RAM Usage:**
- Maximum: 512 MB by default (configurable)
- Chunk cache optimized for memory
- Automatic memory pressure detection

**Disk I/O:**
- Background priority I/O operations
- Minimal impact on system performance
- Batches operations to reduce seeks

**Network:**
- Bandwidth limits supported
- WiFi-only mode for mobile devices
- Automatic retry with exponential backoff

---

## Monitoring & Troubleshooting

### Agent Status Check

**Windows:**
```powershell
# Check service status
Get-Service -Name "DistributedStorageAgent"

# View recent logs
Get-Content "C:\ProgramData\DistributedStorageAgent\logs\storage-agent.log" -Tail 50
```

**macOS:**
```bash
# Check if running
ps aux | grep storage-agent

# View logs
tail -f ~/Library/Logs/DistributedStorageAgent/storage-agent.log
```

**Linux:**
```bash
# Check service status
sudo systemctl status storage-agent

# View logs
sudo journalctl -u storage-agent -f

# Or view log file
sudo tail -f /var/log/storage-agent/storage-agent.log
```

### Web Dashboard

Access the local agent dashboard at:
```
http://localhost:9100/dashboard
```

**Dashboard Features:**
- Real-time sync status
- Storage utilization graph
- Chunk inventory list
- Network health metrics
- Recent sync activity log

### Metrics Endpoint (Prometheus)

The agent exposes Prometheus metrics at:
```
http://localhost:9100/metrics
```

**Key Metrics:**
```
storage_agent_chunks_total          # Total chunks stored
storage_agent_storage_bytes_used    # Storage used in bytes
storage_agent_sync_operations_total # Total sync operations
storage_agent_errors_total          # Total errors encountered
storage_agent_last_sync_timestamp   # Last successful sync
```

### Common Issues

**Issue: Agent won't start**

*Symptoms:* Service fails to start, immediate exit

*Solutions:*
1. Check configuration file syntax:
   ```bash
   storage-agent --validate-config
   ```

2. Verify API credentials:
   ```bash
   curl -H "Authorization: Bearer YOUR_API_KEY" \
        https://platform.example.com/api/v1/storage/health
   ```

3. Check log file for errors:
   ```bash
   tail -f /var/log/storage-agent/storage-agent.log
   ```

---

**Issue: High CPU/RAM usage**

*Symptoms:* System slowdown, excessive resource consumption

*Solutions:*
1. Reduce resource limits in config:
   ```yaml
   resources:
     max_cpu_percent: 15
     max_ram_mb: 256
     only_when_idle: true
   ```

2. Reduce concurrent transfers:
   ```yaml
   sync:
     max_concurrent_transfers: 2
   ```

3. Restart agent to apply changes:
   ```bash
   sudo systemctl restart storage-agent
   ```

---

**Issue: Chunks not syncing**

*Symptoms:* Chunk count not increasing, sync failures

*Solutions:*
1. Check network connectivity:
   ```bash
   ping platform.example.com
   ```

2. Verify firewall rules allow outbound HTTPS (port 443)

3. Check storage space available:
   ```bash
   df -h
   ```

4. Review sync errors in logs:
   ```bash
   grep "ERROR" /var/log/storage-agent/storage-agent.log
   ```

---

**Issue: Verification failures**

*Symptoms:* Chunks marked as corrupted, repeated re-downloads

*Solutions:*
1. Check disk health:
   ```bash
   # Linux
   sudo smartctl -a /dev/sda
   
   # macOS
   diskutil verifyVolume /
   
   # Windows
   chkdsk C: /F
   ```

2. Clear corrupted chunks:
   ```bash
   storage-agent --clear-corrupted-chunks
   ```

3. Enable auto-repair:
   ```yaml
   advanced:
     auto_repair_corrupted: true
   ```

---

## Security

### Data Security

**Encryption:**
- All chunks encrypted with AES-256-CBC
- Unique encryption key per file (never stored on nodes)
- Chunks are individually encrypted before transmission

**Integrity:**
- SHA-256 hash verification for every chunk
- Cryptographic verification prevents tampering
- Automatic corruption detection and repair

**Privacy:**
- Node agents never access plaintext data
- No visibility into file content or metadata
- Zero-knowledge architecture

### Network Security

**Authentication:**
- API key-based authentication
- Keys rotated periodically
- Unique key per device

**Transport:**
- TLS 1.3 for all communications
- Certificate pinning supported
- Mutual TLS (mTLS) optional

**Access Control:**
- Per-tenant isolation
- Node registration requires authentication
- Administrator approval for new devices

### Local Security

**File System:**
- Chunks stored with restrictive permissions (0600)
- Configuration file protected (0600)
- Log files protected (0640)

**Process:**
- Runs as non-privileged user
- Limited system permissions
- Sandboxed on supported platforms

---

## FAQ

### General Questions

**Q: How much bandwidth does the agent use?**

A: Bandwidth usage depends on:
- Number of chunks assigned (typically 10-100 MB initial sync)
- Sync frequency (every 5 minutes check, only downloads if needed)
- Average: 10-50 MB per day for typical workloads
- Configurable bandwidth limits available

**Q: Does the agent work on battery power?**

A: Yes, but with conservative settings:
- Reduces CPU usage to 10%
- Pauses sync operations when battery < 20%
- Resumes when plugged in
- Can be disabled with `sync_only_on_wifi: true`

**Q: Can I see what data is stored on my device?**

A: You can see:
- Chunk count and total size
- Chunk IDs (encrypted identifiers)
- Storage utilization

You cannot see:
- Original file names
- File content (chunks are encrypted)
- Which organization files they belong to

**Q: What happens if I uninstall the agent?**

A: 
- Agent notifies server of offline status
- Chunks are marked as unavailable
- Server redistributes chunks to other nodes
- Local chunk data can be safely deleted
- No data loss occurs (redundancy ensures availability)

**Q: Can administrators see my device specifications?**

A: Administrators can see:
- Device type (desktop, laptop, server)
- OS type and version
- Available storage capacity
- CPU cores, RAM, disk space (approximate)

Administrators cannot see:
- Installed applications
- User files or documents
- Browser history or personal data
- Specific hardware serial numbers

---

### Technical Questions

**Q: What happens during a network outage?**

A: 
- Agent enters offline mode gracefully
- Preserves locally stored chunks
- Retries connection with exponential backoff
- Resumes sync when connectivity restored
- No data loss, automatic recovery

**Q: How does chunk reconstruction work?**

A: Using **Erasure Coding** (similar to RAID):
- File split into N data chunks + M parity chunks
- Can reconstruct from any N chunks
- Example: 10 data + 3 parity = survive 3 node failures
- Agent automatically participates in reconstruction

**Q: Can I limit sync to specific hours?**

A: Yes, configure schedule:
```yaml
sync:
  schedule:
    enabled: true
    allowed_hours: "22:00-06:00"  # Sync only 10 PM - 6 AM
    allowed_days: ["Saturday", "Sunday"]  # Optional: weekend only
```

**Q: Does the agent support proxy servers?**

A: Yes:
```yaml
server:
  proxy: "http://proxy.example.com:8080"
  proxy_user: "user"
  proxy_pass: "password"
```

**Q: Can I run multiple agents on one machine?**

A: Not recommended. Each device should run one agent instance. Running multiple instances can cause:
- Duplicate chunk storage
- Resource contention
- Configuration conflicts

---

### Administrator Questions

**Q: How do I approve/deny device registration?**

A: In the admin dashboard:
1. Navigate to **Storage > Nodes**
2. Filter by "Pending Approval"
3. Review device specifications
4. Click "Approve" or "Deny"

**Q: Can I set organization-wide storage limits?**

A: Yes:
```yaml
# Global policy (deployed via config management)
storage:
  max_storage_gb: 50  # Cap at 50 GB per device
  
resources:
  max_cpu_percent: 20
```

**Q: How do I prioritize specific devices?**

A: Set higher priority for critical infrastructure:
- High-capacity servers: Priority 9-10
- Desktop workstations: Priority 5-7
- Laptops/mobile: Priority 1-3

Chunks are preferentially assigned to higher priority nodes.

**Q: Can I remotely disable a node?**

A: Yes, via API or dashboard:
```bash
curl -X POST https://platform.example.com/api/v1/storage/enable-node \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -d '{"node_id": "NODE_ID", "enabled": false}'
```

---

## Support

For additional support:
- **Documentation:** https://docs.example.com/storage-agent
- **Support Portal:** https://support.example.com
- **Email:** storage-support@example.com
- **Phone:** +1-800-STORAGE

**🌐 Distributed Storage - Reliable, Secure, Decentralized**
