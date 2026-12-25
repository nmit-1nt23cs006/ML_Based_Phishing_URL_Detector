"""Run python backend/train.py path/to/phiusiil.zip from the repository root."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import tldextract
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import GroupShuffleSplit

from feature_extractor import extract_features, get_feature_names

suffix = tldextract.TLDExtract(suffix_list_urls=())


def clean(value):
    url = value.strip()
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        if parsed.scheme not in ("http", "https") or not host or "." not in host:
            return None, None
        if any(c.isspace() for c in host) or parsed.port == 0:
            return None, None
        host = host.rstrip(".")
        group = suffix(host).top_domain_under_public_suffix or host
        return parsed._replace(netloc=parsed.netloc.lower()).geturl(), group
    except ValueError:
        return None, None


def report(name, y, pred):
    print(name, len(y), dict(zip(["accuracy", "precision", "recall", "f1"],
          [round(float(metric(y, pred)), 5) for metric in
           (accuracy_score, precision_score, recall_score, f1_score)])), flush=True)


def export_tree(tree, node=0):
    left = tree.children_left[node]
    if left == -1:
        return round(float(tree.value[node, 0, 0]), 9)
    return [int(tree.feature[node]), float(tree.threshold[node]),
            export_tree(tree, left), export_tree(tree, tree.children_right[node])]


def train(archive):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != "0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a":
        raise ValueError("Expected the original UCI PhiUSIIL archive")
    uci = pd.read_csv(archive, usecols=["URL", "label"]).rename(columns={"URL": "url"})
    uci["label"] = 1 - uci.label
    original = pd.read_csv("data/dataset.csv")
    rows = pd.concat([original, uci], keys=["original", "uci"]).reset_index(level=0)
    rows["url"], rows["group"] = zip(*map(clean, rows.url))
    rows = rows.dropna()
    rows = rows[rows.groupby("url").label.transform("nunique") == 1].drop_duplicates("url")
    print(rows.groupby(["level_0", "label"]).size(), flush=True)
    x = np.array(list(map(extract_features, rows.url)))
    assert x.shape == (len(rows), 12)
    y = rows.label.to_numpy()
    old = rows.level_0.to_numpy() == "original"
    split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test = next(split.split(x, y, rows.group))
    assert not set(rows.group.iloc[test]).intersection(rows.group.iloc[train_idx])
    baseline = RandomForestClassifier(n_estimators=100, max_depth=10,
                                      random_state=42, class_weight="balanced")
    baseline.fit(x[train_idx[old[train_idx]]], y[train_idx[old[train_idx]]])
    model = GradientBoostingClassifier(n_estimators=65, max_depth=4,
                                       min_samples_leaf=25, random_state=42)
    # Add realistic navigation variants only for known legitimate training hosts.
    rng = np.random.default_rng(42)
    variants = []
    paths = ["/", "/login", "/about", "/en/contact/", "/docs/guide/index.html",
             "/blog/2024/product-update", "/search?q=python", "/projects/web_app_demo",
             "/articles/12345/introduction-to-data-science", "/account/settings",
             "/help/faq", "/products/category/item.html", "/user/software_project_name",
             "/news/local/report", "/shop/item?id=123", "/index.php"]
    for url in rows.url.iloc[train_idx[y[train_idx] == 0]]:
        host = urlsplit(url).hostname.removeprefix("www.")
        scheme = "https://" if rng.random() < 0.9 else "http://"
        variants.append(extract_features(scheme + host))
        prefix = rng.choice(["", "www.", "docs.", "support."])
        variants.append(extract_features(scheme + prefix + host + rng.choice(paths)))
    fit_x = np.vstack([x[train_idx], variants])
    fit_y = np.concatenate([y[train_idx], np.zeros(len(variants), dtype=int)])
    weights = np.concatenate([np.where(old[train_idx], 4.0, 1.0),
                              np.full(len(variants), 0.35)])
    model.fit(fit_x, fit_y, sample_weight=weights)
    for name, subset in [("combined", test), ("uci", test[~old[test]]),
                         ("original", test[old[test]])]:
        report(name + " baseline", y[subset], baseline.predict(x[subset]))
        report(name + " candidate", y[subset], model.predict(x[subset]))
    artifact = dict(features=get_feature_names(), rate=model.learning_rate,
                    bias=float(model.init_.predict_log_proba(x[:1])[0] @ [-1, 1]),
                    trees=[export_tree(tree.tree_) for tree in model.estimators_[:, 0]])
    Path("backend/classifier.json").write_text(json.dumps(artifact, separators=(",", ":")) + "\n")
    from model import load_model, probability
    exported = load_model()
    scores = [probability(row, exported) for row in x[test].tolist()]
    np.testing.assert_allclose(scores, model.predict_proba(x[test])[:, 1], atol=1e-8, rtol=0)


if __name__ == "__main__":
    train(Path(sys.argv[1]))
