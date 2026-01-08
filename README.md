
```markdown
#📦 FedEx DCA Collections Platform

> **Intelligent Debt Collection Agency Management System**  
> Built for FedEx SMART Hackathon - Demonstrating operational excellence through intelligent automation

---

## 🎯 Overview

The **FedEx DCA Collections Platform** is a complete operational system for managing debt collection agencies (DCAs) and accounts receivable cases. It features intelligent case allocation, workflow management, performance analytics, and compliance tracking.

### Key Features

✅ **Intelligent Allocation Engine**
- Multi-factor matching (industry, geography, segment, workload)
- Full explainability with alternative rankings
- Manual override capability with audit trail

✅ **Role-Based Authentication**
- Three user roles: Analyst, DCA, Admin
- Secure login system with session management
- Role-specific dashboards and permissions

✅ **Case Management Workflow**
- Complete lifecycle tracking (NEW → CONTACTED → PTP → RESOLVED)
- State machine with validation
- SLA tracking and breach detection

✅ **DCA Performance Scoreboard**
- Success rates by segment
- SLA compliance tracking
- Workload distribution and capacity management

✅ **Complete Audit Trail**
- Immutable activity log
- Filters and search capabilities
- CSV export for compliance reporting

✅ **Cash Flow Forecast**
- 90-day recovery prediction
- Interactive What-If analysis
- Scenario planning for management

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd fedex-dca-platform
```

2. **Create a virtual environment**
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run the application**
```bash
streamlit run app.py
```

5. **Access the app**
- Open your browser to: `http://localhost:8501`
- The app will auto-load demo data on first run

---

## 👤 Demo Accounts

### Analyst Account
- **Email:** `analyst@fedex.com`
- **Password:** `analyst123`
- **Access:** Portfolio Dashboard, Analytics, Case Management, Reports

### DCA Account
- **Email:** `dca@agency.com`
- **Password:** `dca123`
- **Access:** DCA Queue (My Queue), Assigned Cases

### Admin Account (Full Access)
- **Email:** `admin@fedex.com`
- **Password:** `admin123`
- **Access:** All features including system administration

---

## 📁 Project Structure

```
fedex-dca-platform/
├── app.py                          # Main application entry point
├── auth.py                         # Authentication & session management
├── config.py                       # Configuration settings
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── database/
│   ├── __init__.py
│   ├── schema.py                   # Database schema definition
│   └── db_manager.py               # Database operations
│
├── engine/
│   ├── __init__.py
│   ├── allocation_engine.py        # Intelligent case-to-DCA matching
│   └── workflow_engine.py          # Case state machine
│
├── models/
│   ├── __init__.py
│   └── ml_predictor.py             # Risk scoring and predictions
│
├── views/
│   ├── __init__.py
│   ├── portfolio_dashboard.py      # Portfolio overview & metrics
│   ├── priority_list.py            # High-priority cases
│   ├── case_list.py                # Case browser
│   ├── case_detail.py              # Individual case view
│   ├── dca_scoreboard.py           # DCA performance metrics
│   ├── dca_queue.py                # DCA agent work queue
│   ├── allocation_detail.py        # Allocation explainability
│   ├── audit_trail.py              # Activity log & compliance
│   └── cash_flow_forecast.py       # Financial forecasting
│
└── data/
    ├── __init__.py
    └── demo_data_generator.py      # Demo data creation
```

---

## 🎓 User Guide

### For Analysts

1. **Portfolio Dashboard**
   - View overall portfolio metrics
   - Risk distribution by level
   - Status breakdown by case count and amount
   - Click "Allocate Portfolio" to assign cases to DCAs

2. **Priority List**
   - See high-risk cases requiring immediate attention
   - Filter by risk level and status
   - Take quick actions on urgent cases

3. **Case Management**
   - Browse all cases with filters
   - View detailed case information
   - Update case status and add notes

4. **Allocation Detail View**
   - See why cases were assigned to specific DCAs
   - View match score breakdowns
   - Manually override allocations if needed

### For DCA Agents

1. **DCA Queue (My Queue)**
   - View your assigned cases prioritized by urgency
   - See SLA countdown timers
   - Take quick actions: Contact, Log PTP, Resolve

2. **Case Management**
   - View detailed information on your cases
   - Update case status as you work them
   - Log all contact attempts and outcomes

### For Admins

- Full access to all features
- Can view all DCAs and cases
- Access to audit trail and compliance reports
- System configuration and user management

---

## 🔧 Configuration

### Database Configuration

The app uses SQLite for data storage. Configuration in `config.py`:

```python
DATABASE_PATH = os.path.join(os.getcwd(), "fedex_dca.db")
```

To reset the database:
1. Stop the app
2. Delete `fedex_dca.db`
3. Restart the app (demo data auto-loads)

### Allocation Weights

Customize how cases are matched to DCAs in `config.py`:

```python
ALLOCATION_WEIGHTS = {
    "industry_fit": 0.25,       # Industry specialization match
    "geography_fit": 0.20,      # Geographic specialization match
    "segment_fit": 0.15,        # Customer segment match
    "workload_balance": 0.20,   # DCA capacity utilization
    "success_rate": 0.20        # Historical success rate
}
```

### SLA Thresholds

Adjust SLA timeframes (in days) in `config.py`:

```python
SLA_THRESHOLDS = {
    "NEW": 3,           # First contact attempt
    "CONTACTED": 7,     # Follow-up after contact
    "PTP": 14,          # Payment plan monitoring
    "BROKEN_PTP": 3     # Urgent follow-up on broken promises
}
```

---

## 📊 Demo Data

The app automatically generates 50 demo cases and 10 DCAs on first run:

- **Cases:** Diverse industries, geographies, segments, and risk levels
- **DCAs:** Various specializations and capacity levels
- **Activity:** Pre-populated contact history and status updates

---

## 🛠️ Technical Stack

- **Frontend:** Streamlit (Python web framework)
- **Database:** SQLite (embedded SQL database)
- **Authentication:** Session-based with SHA-256 password hashing
- **Data Processing:** Pandas, NumPy
- **Charts:** Streamlit native charts

---

## 🔒 Security Features

- Password hashing (SHA-256)
- Session-based authentication
- Role-based access control (RBAC)
- Activity audit logging
- Input validation and sanitization

---

## 🚀 Future Enhancements (Production Phase)

### Integration
- [ ] Real-time ERP/AR system integration
- [ ] Email and SMS notification system
- [ ] Payment gateway integration
- [ ] Third-party credit bureau APIs

### Intelligence
- [ ] ML model training on historical data
- [ ] Predictive analytics for default probability
- [ ] Natural language processing for contact notes
- [ ] Automated playbook recommendations

### Automation
- [ ] RPA for legacy system interaction
- [ ] Automated payment reminders
- [ ] Smart routing based on availability
- [ ] Automated reporting and dashboards

### Mobile
- [ ] Mobile app for DCA agents
- [ ] Push notifications for urgent cases
- [ ] Offline mode for field work
- [ ] Voice-to-text for contact logging

### Enterprise
- [ ] Multi-tenant architecture
- [ ] Advanced security (OAuth2, MFA)
- [ ] Advanced analytics and BI tools
- [ ] Compliance framework (SOC2, PCI-DSS)

---

## 📝 License

This project was created for the FedEx SMART Hackathon.

---

## 👥 Contributors

Built with ❤️ for FedEx SMART Hackathon

---

## 📞 Support

For questions or issues, please open an issue in the repository.

---

**Built to demonstrate operational excellence through intelligent automation** 🚀
```
