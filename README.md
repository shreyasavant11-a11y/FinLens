# FinLens – Investment Risk Prediction & Portfolio Analysis

FinLens is an investment portfolio analysis platform designed to help users understand portfolio risk, explore investment strategies, and examine market-crash scenarios using historical market data and machine learning.

## Features

- **Portfolio Manager:** Manage and review investment portfolios.
- **Risk Intelligence:** Analyze portfolio risk using historical market data.
- **Strategy Lab:** Explore investment strategies and evaluate their performance.
- **Crash Lab:** Examine portfolio behaviour during historical market-crash scenarios.

## Technology Stack

| Component        | Technologies                 |
| ---------------- | ---------------------------- |
| Frontend         | React, Vite, Axios, Recharts |
| Backend          | Node.js, Express.js          |
| Database         | MongoDB, Mongoose            |
| ML Services      | Python, FastAPI              |
| Data Analysis    | Pandas, NumPy, SciPy         |
| Machine Learning | Scikit-learn                 |
| Market Data      | yfinance                     |

## Project Structure

```text
FinLens/
├── frontend/          # React frontend
├── backend/           # Express backend and API routes
├── ml_service/        # ML, risk and strategy services
├── sample_data/       # Historical market price dataset
└── README.md
```

## Getting Started

### Prerequisites

- Node.js and npm
- Python 3.10 or later
- MongoDB connection

### 1. Clone the Repository

```bash
git clone https://github.com/shreyasavant11-a11y/FinLens.git
cd FinLens
```

### 2. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs using Vite, normally at `http://localhost:5173`.

### 3. Start the Backend

Open a separate terminal:

```bash
cd backend
npm install
npm run dev
```

The Express backend runs on port `5000` by default.

Configure the required MongoDB connection settings in your local backend environment before starting the server.

### 4. Set Up the ML Services

Open a separate terminal:

```bash
cd ml_service
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the Risk ML service:

```bash
uvicorn main:app --reload --port 8000
```

Start the Strategy and Crisis Lab service in another terminal:

```bash
uvicorn strategy_app:app --reload --port 8001
```

## Historical Market Data

The project uses historical stock-price data for selected Indian stocks and the NIFTY 50 benchmark.

The dataset is available in:

- `sample_data/historical_prices.csv`
- `ml_service/data/historical_prices.csv`

The Strategy and Crisis Lab data loader uses `sample_data/historical_prices.csv` by default.

## Important

- Configure your own local environment variables and database connection.
- Do not commit API keys, database credentials, or `.env` files.
- Historical market analysis is for educational and informational purposes and should not be treated as financial advice.

## Contributors

Developed as a collaborative project.
