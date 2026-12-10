"""Inspect temporal features for a fixed subset of the frozen RAIN catalogue.

This is a read-only feasibility check, not a periodicity classifier.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from alerce.core import Alerce


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--per-class', type=int, default=5)
    args = parser.parse_args()
    if args.per_class < 1:
        parser.error('--per-class must be positive')
    catalog = pd.read_csv('data/real_ztf_catalog.csv')
    client = Alerce()
    results = []
    for label in ('Variable_Estelar', 'SN_Ia', 'SN_II'):
        rows = catalog[(catalog.true_class == label) & catalog.object_id.str.startswith('ZTF', na=False)]
        rows = rows.sample(n=min(len(rows), args.per_class), random_state=42)
        for oid in rows.object_id:
            record = {'object_id': oid, 'reference_class': label}
            try:
                try:
                    features = client.query_features(oid, survey='ztf', format='pandas')
                except TypeError:
                    features = client.query_features(oid, format='pandas')
                if features is None or features.empty:
                    record['status'] = 'empty'
                else:
                    frame = features.reset_index()
                    mask = frame.astype(str).apply(lambda col: col.str.contains(r'period|PPE|power.?rate|harmonic', case=False, regex=True, na=False)).any(axis=1)
                    subset = frame.loc[mask]
                    # Accommodate APIs that return a wide rather than long table.
                    columns = [c for c in frame.columns if any(k in str(c).lower() for k in ('period', 'ppe', 'power_rate', 'harmonic'))]
                    if columns:
                        subset = frame[columns]
                    record.update(status='ok', columns=[str(c) for c in frame.columns], feature_count=len(frame), temporal_features=json.loads(subset.to_json(orient='records')))
            except Exception as exc:
                record.update(status='error', error=f'{type(exc).__name__}: {exc}')
            results.append(record)
            print(f'{label:16} {oid:15} {record["status"]:6} temporal rows={len(record.get("temporal_features", []))}', flush=True)
            if record['status'] == 'error':
                print('  ', record['error'], flush=True)
            if record['status'] == 'ok':
                print('  ', str(record['temporal_features'][:3])[:500], flush=True)
    out = Path('reports/periodicity_pilot.json')
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'queried_at_utc': datetime.now(timezone.utc).isoformat(), 'seed': 42, 'per_class': args.per_class, 'objects': results}, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'\nReport: {out}')
    print('Successful queries:', sum(r['status'] == 'ok' for r in results), '/', len(results))


if __name__ == '__main__':
    main()
