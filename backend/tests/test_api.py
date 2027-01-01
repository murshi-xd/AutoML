import io
import os
import zipfile

import pytest

CSV = (
    "Lot Area,SalePrice,MS Zoning,Notes\n"
    "8450,208500,RL,\n9600,181500,RL,a\n11250,223500,RL,b\n9550,140000,RL,c\n"
    "14260,250000,RM,d\n14115,143000,RM,e\n"
)


def upload(client, content=CSV, filename="houses.csv", **form):
    if isinstance(content, str):
        content = content.encode()
    return client.post("/upload_file", data={"file": (io.BytesIO(content), filename), **form})


def first_dataset(client):
    return client.get("/datasets").get_json()["datasets"][0]["_id"]


@pytest.fixture
def owner(login):
    client = login()
    assert upload(client).status_code == 200
    client.dataset_id = first_dataset(client)
    return client


# Login

@pytest.mark.parametrize("method, path", [
    ("get", "/datasets"), ("get", "/datasets/1"), ("delete", "/datasets/1"),
    ("post", "/upload_file"), ("post", "/eda_visual"), ("post", "/save_plot"),
    ("get", "/get_plots"), ("delete", "/delete_plot/1"), ("post", "/run_pipeline"),
    ("get", "/list_experiments"), ("get", "/list_all_runs"), ("get", "/list_runs/1"),
    ("get", "/experiment_info/1"), ("get", "/run_by_id/1"),
])
def test_routes_need_login(db, method, path):
    from app import app
    assert getattr(app.test_client(), method)(path).status_code == 401


def test_health_is_public(db):
    from app import app
    assert app.test_client().get("/").status_code == 200


def test_only_the_frontend_may_read_responses(owner):
    allowed = owner.get("/datasets", headers={"Origin": "http://localhost:5173"})
    other = owner.post("/eda_visual", json={}, headers={"Origin": "https://evil.example"})
    assert allowed.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "Access-Control-Allow-Origin" not in other.headers


# Uploads

def test_upload_ignores_user_id_from_request(login, db):
    client = login()
    response = upload(client, user_id="../../someone-else", custom_name="../../escape")
    assert response.status_code == 200
    dataset = db["datasets"].find_one()
    assert dataset["user_id"] == client.user_id
    folder = os.path.join(os.getcwd(), "uploads", client.user_id)
    assert os.path.realpath(dataset["processed_file_path"]).startswith(os.path.realpath(folder))


@pytest.mark.parametrize("content, filename, message", [
    ("hello", "notes.txt", "Only ZIP, CSV and Excel"),
    ("", "empty.csv", "No columns to parse"),
    ("a,b\n1,2\n1,2,3,4\n", "corrupt.csv", "Error tokenizing data"),
])
def test_bad_files_are_rejected(login, content, filename, message):
    response = upload(login(), content, filename)
    assert response.status_code == 400
    assert message in response.get_json()["error"]


def make_zip(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def test_zip_uploads_do_not_mix(login):
    first, second = login(), login()
    assert upload(first, make_zip({"a.csv": "x\n1\n", "folder/b.csv": "x\n2\n"}), "one.zip").status_code == 200
    assert upload(second, make_zip({"c.csv": "x\n3\n"}), "two.zip").status_code == 200

    def rows(client):
        return client.get(f"/datasets/{first_dataset(client)}").get_json()["dataset"]["eda"]["shape"][0]

    assert (rows(first), rows(second)) == (2, 1)


def test_deleting_a_dataset_removes_its_files(owner, db):
    paths = [db["datasets"].find_one()["processed_file_path"], db["files"].find_one()["file_path"]]
    assert all(os.path.exists(path) for path in paths)
    assert owner.delete(f"/datasets/{owner.dataset_id}").status_code == 200
    assert not any(os.path.exists(path) for path in paths)


# Other users' data

def test_other_users_cannot_reach_a_dataset(owner, login):
    other = login()
    plot = {"dataset_id": owner.dataset_id, "plot_type": "heatmap", "plot_json": {"data": []}}
    assert other.get("/datasets").get_json()["datasets"] == []
    assert other.get(f"/datasets/{owner.dataset_id}").status_code == 404
    assert other.delete(f"/datasets/{owner.dataset_id}").status_code == 404
    assert other.post("/eda_visual", json=plot).status_code == 404
    assert other.post("/save_plot", json=plot).status_code == 404
    assert other.post("/run_pipeline", json={"dataset_id": owner.dataset_id}).status_code == 404
    assert owner.get(f"/datasets/{owner.dataset_id}").status_code == 200


def test_other_users_cannot_reach_plots_or_runs(owner, login, db):
    saved = owner.post("/save_plot", json={
        "dataset_id": owner.dataset_id, "plot_type": "heatmap", "plot_json": {"data": []},
    })
    plot_id = saved.get_json()["plot_id"]
    db["pipeline_runs"].insert_one({
        "_id": "run", "user_id": owner.user_id, "dataset_id": owner.dataset_id,
        "mlflow_run_id": "m1", "mlflow_experiment_id": "e1", "status": "completed",
    })

    other = login()
    assert other.get("/get_plots").get_json() == []
    assert other.delete(f"/delete_plot/{plot_id}").status_code == 404
    for path in ("/list_experiments", "/list_all_runs", "/list_runs/e1"):
        assert other.get(path).get_json() == []
        assert len(owner.get(path).get_json()) == 1
    for path in ("/experiment_info/m1", "/run_by_id/run"):
        assert other.get(path).status_code == 404
        assert owner.get(path).status_code == 200
    assert owner.delete(f"/delete_plot/{plot_id}").status_code == 200


# Plots

@pytest.mark.parametrize("plot", [
    {"plot_type": "histogram", "column": "SalePrice"},
    {"plot_type": "boxplot", "column": "SalePrice"},
    {"plot_type": "heatmap"},
    {"plot_type": "missing"},
    {"plot_type": "scatter", "column": "Lot Area", "column2": "SalePrice"},
    {"plot_type": "correlation_top_n", "column": "SalePrice", "top_n": 5},
    {"plot_type": "category_distribution", "column": "MS Zoning"},
    {"plot_type": "violin", "column": "SalePrice"},
    {"plot_type": "pairplot"},
    {"plot_type": "jointplot", "column": "Lot Area", "column2": "SalePrice"},
], ids=lambda plot: plot["plot_type"])
def test_plots(owner, plot):
    response = owner.post("/eda_visual", json={"dataset_id": owner.dataset_id, **plot})
    assert response.status_code == 200
    assert response.get_json()["data"]
