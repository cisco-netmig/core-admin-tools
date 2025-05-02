# Netmig Admin Tools (Netmig-At)

**Netmig-At** is the administrative companion tool, designed to help administrators manage script repositories, monitor user activity, and track automation savings across teams.

> ⚙️ Built using Python and PyQt5, Netmig-At provides a clean, intuitive interface for script management and administrative insight.

---

## 📌 Features

### 🧰 Script Management
- Upload new automation scripts directly to the SCP server.
- Update or delete existing scripts via a simple GUI form.
- View complete metadata including name, version, author, tags, requirements, and full script documentation.

### 📊 Savings Dashboard
- Visualize **monthly savings** using bar charts.
- Analyze **script-wise savings** with interactive pie charts.
- All time and effort savings are reported in `HH:MM` format and aggregated by month/year.

### 📜 Logging Dashboard
- Inspect logs of script runs initiated via Netmig.
- Filter logs by **user**, **level**, **timestamp**, and **module**.
- Provides insights into usage trends and script-level activity.

---

You can install requirements via:

```bash
pip install -r requirements.txt
```

---

## 🚀 Running the App

```bash
python netmig-at.py
```

Ensure your configuration points to the correct SCP server and Netmig script path.

---

## 🧩 Related Tools

- [Netmig](https://wwwin-github.cisco.com/sanjeekr/netmig-app): The primary client tool used by users to execute and install/update scripts.

---

## 📄 License

MIT License © 2025 Sanjeev Krishna

---