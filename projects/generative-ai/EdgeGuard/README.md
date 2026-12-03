# EdgeGuard

**Status: in progress.** EdgeGuard is an offline prototype for an analyst who
wants to prioritize unusual network flows for review. It trains an Isolation
Forest on baseline traffic and flags unusual flows from a separate CSV. A flag
is a reason to investigate, **not** proof of an attack.

This is the first baseline implementation, not the previously proposed
autoencoder or a real-time detector. It has not been evaluated on real network
traffic or validated for operational use. See the [project board](../../README.md).

## Run locally

Requires Python 3.10+ and the dependencies in `requirements.txt`:

```bash
cd projects/generative-ai/EdgeGuard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python web.py
```

Open `http://127.0.0.1:8765` and upload
`examples/baseline.csv`, train, and then upload `examples/flows.csv` to analyze.
The interface shows up to 100 flows (flagged first) and can download all scored
rows as CSV. Use `python web.py --port 8766` to choose another local port.

For a quick exercise, select **Generate demo data** above setup. It selects a
synthetic 80-flow baseline and a separate 15-flow review file in the browser;
no files are saved and no network traffic is captured. Train, then analyze the
selected flows. Three rows contain planted long-duration, high-byte and
high-packet patterns. The review table highlights these labels separately from
the model's predictions, and the download retains them as `simulated_pattern`.
The generated patterns are synthetic examples, not evidence of attacks or a
real-world benchmark; different settings can change what the model flags.

The web server listens only on `127.0.0.1` and supports files up to 5 MiB.
Models are kept in server memory and results in the browser; Flask may
temporarily spool uploaded files to the system temporary directory.
The model is specific to the current page; retrain after reloading the page,
restarting the server, or if its in-memory model has been evicted. Do not expose
the development server to the network. The browser download saves the report
where you choose.

The web UI randomly splits the baseline CSV into 80% training and 20%
validation (rounded up), using seed 42 for reproducibility. It requires at
least 13 rows, leaving at least 10 for fitting. The model and its threshold
are fitted only on the training rows. The held-out rows are scored afterward;
their flag rate is an outlier rate, **not** accuracy or a false-positive rate.
The CLI still trains on all rows supplied to it.

The **Training flow** panel explains the split, fitting, threshold and held-out
validation one step at a time after training. Use **Next step** and **Previous
step** to read at your own pace, or **Play walkthrough** to advance
automatically; the playback can be paused. Each step describes the concept,
why it matters and what happened in this run. Its feature matrix is scaled for
display only; the model uses the
original values. The fitting trace compares partial-forest scores with the
finished forest, not loss or accuracy. Playback is illustrative, not live
progress. Randomly splitting rows can place related flows in both portions;
use an independent time- or source-separated labeled test set for meaningful
evaluation, and do not tune on that test set.

### Command-line alternative

From the same directory and activated environment:

```bash
python main.py train --input examples/baseline.csv --model demo-model.joblib
python main.py score --input examples/flows.csv --model demo-model.joblib --output demo-results.csv
```

The two small example files are **synthetic**, created only to check the
workflow; they are not a benchmark. Inspect `demo-results.csv`: the original
columns are retained and `anomaly_score` and `is_anomaly` are appended.
Larger scores mean more unusual; a positive score is flagged (`is_anomaly=1`).
Existing model and output files are never overwritten: choose new paths or
remove your own previous demo files before rerunning.

Run the focused tests:

```bash
python -m unittest discover -s tests -v
```

## Bring your own network flows

Input is a UTF-8 CSV with a header and these numeric, finite, nonnegative
columns:

| Column | Meaning |
| --- | --- |
| `duration_seconds` | Flow duration in seconds |
| `total_bytes` | Bytes in both directions combined |
| `packet_count` | Packets in both directions combined |

Other columns, such as a flow ID or a ground-truth label, are preserved in
scored output but are not model features. The input may not already have
`anomaly_score` or `is_anomaly` columns. Train on at least 10 representative
baseline flows and score a **separate** set of flows:

```bash
python main.py train --input /path/to/baseline.csv --model /path/to/model.joblib
python main.py score --input /path/to/held-out-flows.csv --model /path/to/model.joblib --output /path/to/results.csv
```

`--contamination` sets the assumed anomaly fraction in training data and hence
the decision threshold; it defaults to `0.05` and must be in `(0, 0.5]`. This
does not guarantee the same alert rate on new data. Choose it using separate
validation data rather than treating the default as a security threshold.

## Candidate dataset: CICIDS2017

[CICIDS2017 on Kaggle](https://www.kaggle.com/datasets/mohanedmohammednaji/cicids2017)
is a possible source of labeled flows. The [original dataset documentation](https://www.unb.ca/cic/datasets/ids-2017.html)
describes lab-generated benign activity, attack scenarios, collection dates,
and the required citation. This is a 2017 laboratory dataset, not a
representation of all current production traffic.

Download and access are subject to Kaggle and dataset terms. The Kaggle listing
reports its license as **unknown**; check permissions before redistributing
data. The original source asks users to cite Sharafaldin, Lashkari, and
Ghorbani, *Toward Generating a New Intrusion Detection Dataset and Intrusion
Traffic Characterization* (ICISSP 2018).

The Kaggle data has not yet been downloaded or evaluated in this repository.
Its CICFlowMeter columns do **not** match the input schema directly. A future
preparation step must verify the downloaded file's schema, convert duration
units, sum forward and backward bytes and packet counts, retain labels for
evaluation, and exclude attack rows from training. Keep training, validation,
and test flows separate; report precision, recall, false-positive rate, and
per-attack results alongside a simple baseline. Do not select thresholds on the
test set.

## Safety and limitations

- No live capture, alert delivery, blocking, or TensorFlow Lite export exists.
- The model detects statistical outliers, not necessarily malicious activity;
  it may miss attacks and flag normal changes. The example is not evidence of
  real-world detection accuracy.
- Use only trusted model files: `joblib.load` can execute code when loading a
  malicious file. Keep model and scikit-learn versions consistent.
- Flow data and reports can contain sensitive metadata. Store them securely,
  avoid committing private traffic, and follow applicable privacy policies.
- CSV output preserves input values. Treat untrusted CSV as unsafe to open in
  spreadsheet software that evaluates formulas.

## Next milestone

Prepare a permitted labeled dataset, implement and validate its conversion,
then evaluate the baseline on held-out data before adding live collection or
deployment. See [QuickStart.md](QuickStart.md) for a concise command reference.

## License

Code is provided under the [MIT license](LICENSE); external datasets have
their own terms.
