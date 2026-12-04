# EdgeGuard quick start

From this directory, create and activate a Python 3.10+ virtual environment,
then run:

```bash
python -m pip install -r requirements.txt
python web.py
```

Visit `http://127.0.0.1:8765`, train with `examples/baseline.csv`, and analyze
`examples/flows.csv`. Alternatively, run the command-line demo:

```bash
python main.py train --input examples/baseline.csv --model demo-model.joblib
python main.py score --input examples/flows.csv --model demo-model.joblib --output demo-results.csv
python -m unittest discover -s tests -v
```

The included data is synthetic. The commands do not overwrite existing files.
For the input schema, limitations, and a candidate Kaggle dataset, see the
[README](README.md).
