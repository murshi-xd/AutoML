# AutoML Studio

A web app for exploring a dataset and training a baseline regression model without writing code. Upload a file, look at the data, choose how to clean it, and compare your training runs.

## Features

- Sign in with Google. Each user sees only their own datasets, plots and runs.
- Upload CSV, Excel or ZIP files. Files inside a ZIP are combined into one dataset.
- See column types, missing values, summary statistics and sample rows
- Create ten kinds of interactive plot, and save the ones you want to keep
- Choose how to handle missing values, scaling and outliers, then train a model
- Review metrics and settings for every run, tracked with MLflow

## How a training run works

```mermaid
flowchart LR
  A[Load data] --> B[Fill missing values] --> C[Scale features] --> D[Handle outliers]
  D --> E[Split 80/20] --> F[Train model] --> G[Evaluate]
  F --> M[(MLflow)]
  G --> DB[(MongoDB)]
```

Each box is a [ZenML](https://www.zenml.io/) step. The options within a step, such as z-score or IQR for outliers, are separate classes behind a shared interface, so adding a new one doesn't change the rest of the pipeline.

| Folder | What it does |
|---|---|
| `frontend/` | React 19 and Vite interface, using Ant Design, Tailwind CSS and Plotly |
| `backend/routes/`, `backend/controllers/` | Flask API |
| `backend/core/pipelines/`, `backend/core/steps/` | ZenML pipeline and its steps |
| `backend/core/src/` | Data loading, cleaning, splitting and evaluation |
| `sample_data/` | Ames Housing dataset for trying the app |

## Set up

You need a MongoDB database and a Google OAuth client. In Google Cloud Console, add `http://localhost:5004/auth/callback/google` as an authorised redirect URI.

Create the settings file, then fill in the blank values:

```bash
cp backend/.env.example backend/.env
```

### Run it directly

You need Python 3.11 and Node.js 20. Start the backend:

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

In a second terminal, start the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

On a Mac, if training crashes with a fork error, run `export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES` before `python app.py`.

### Run it with Docker

If MongoDB runs on your own machine, set `MONGO_URI` to `mongodb://host.docker.internal:27017`.

```bash
docker compose up --build
```

## Try it

1. Upload `sample_data/AmesHousing.csv`.
2. Open **Run Pipeline** and select the dataset.
3. Choose `mean`, `standard_scaling`, `iqr` and `cap`. Set the outlier and target columns to `SalePrice`, and the feature column to `Gr Liv Area`.
4. Run it, then open the run to see its metrics.

## Tests

With the backend environment active:

```bash
cd backend
pytest
```

The tests use a mock database. They cover uploads, plots, access control and a full training run on the sample data.

## API

All routes need a login, except `/`, `/user` and the login routes.

| Method | Route | Purpose |
|---|---|---|
| GET | `/login/google` | Start Google sign-in |
| GET | `/user` | Get the current user |
| POST | `/upload_file` | Upload a dataset |
| GET | `/datasets` | List datasets |
| GET, DELETE | `/datasets/<id>` | Get or delete a dataset |
| POST | `/eda_visual` | Create a plot |
| POST | `/save_plot` | Save a plot |
| GET | `/get_plots` | List saved plots |
| DELETE | `/delete_plot/<id>` | Delete a saved plot |
| GET | `/preprocessing_options` | List the accepted pipeline options |
| POST | `/run_pipeline` | Train a model |
| GET | `/list_experiments`, `/list_all_runs`, `/list_runs/<experiment_id>` | List experiments and runs |
| GET | `/experiment_info/<mlflow_run_id>`, `/run_by_id/<run_id>` | Get one run |

## Known limitations

- The only model is linear regression, so the target must be a number. Classification and automatic model selection are not built yet.
- Text columns are dropped before training, because outlier handling keeps only numeric columns.
- Outlier handling applies to every numeric column, not just the one selected. With `remove`, this can discard many rows.
- Missing values, scaling and outliers are handled before the train/test split. Test scores can therefore look slightly better than they should.
- Training runs inside the web request, so large datasets can time out.

## Licence

[MIT](LICENSE)
