# Agency MBS Pass-Through PSA Prepayment & Negative Convexity Engine (+ LM Studio)

[![CI](https://github.com/TurkeyKai/agency-mbs-prepayment-oas-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/agency-mbs-prepayment-oas-engine/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **30Y Mortgage Pass-Through Cash Flows, PSA/CPR/SMM, WAL, Negative Convexity & LM Studio Desk Brief (EN + 中文详解)**  
> Pure-Python structured fixed-income engine modeling **30-year Agency MBS** monthly scheduled amortization, **PSA prepayment ramps (CPR/SMM)**, rate-sensitive refinancing contraction/extension risk, **Weighted Average Life (WAL)**, Effective Duration, **Negative Convexity**, and **local LM Studio** securitized-products desk memos.  
> 机构级住房抵押贷款支持证券（Agency MBS）提前还款与负凸性引擎：精确模拟 PSA/CPR/SMM 提前还款曲线、加权平均期限（WAL）、有效久期与负凸性，并接入本地 LM Studio 输出固收交易台简报。

```bash
PYTHONPATH=src python3 -m mbs_oas --wac 0.0625 --yield-rate 0.055 --psa 150 --report docs/sample_report.html
PYTHONPATH=src python3 -m mbs_oas --lm-studio
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
