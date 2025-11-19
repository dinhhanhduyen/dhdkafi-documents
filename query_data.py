#!/usr/bin/env python3
"""Utility to pull required datasets from BigQuery or CSV."""

from __future__ import annotations

import argparse
import datetime as dt
import warnings
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

import pandas as pd

warnings.filterwarnings("ignore")


class DataReader(ABC):
    """Abstract base class for data readers."""

    @abstractmethod
    def get_data(self, data_name: str, **kwargs) -> pd.DataFrame:
        raise NotImplementedError


class FromBigQuery(DataReader):
    """Read data from BigQuery."""

    def __init__(
        self,
        to_date: str,
        mode: str,
        project_id: str,
        location: str,
        lookback: int = 5000,
    ):
        self.project_id = project_id
        self.location = location
        self.lookback = lookback
        self.to_date = to_date
        self.mode = mode

    def _date_filter(self, column: str = "date") -> str:
        if self.mode == "daily":
            return f"WHERE DATE({column}) >= DATE_SUB(DATE('{self.to_date}'), INTERVAL {self.lookback} DAY)"
        if self.mode == "backfill":
            return "WHERE DATE({}) >= '2000-01-01'".format(column)
        raise ValueError("mode must be 'daily' or 'backfill'")

    def stock_evaluation_pb(self) -> str:
        base = self._date_filter("date") if self.mode == "daily" else "WHERE date >= '2000-01-01'"
        return f"""
        SELECT *
        FROM `market_data_warehouse.stock_evaluation_pb`
        {base} AND date <= '{self.to_date}'
        ORDER BY date, sec_cd
        """

    def fundamental_data_daily(self) -> str:
        base = self._date_filter("date") if self.mode == "daily" else "WHERE date >= '2000-01-01'"
        return f"""
        SELECT *
        FROM `market_data_warehouse.fundamental_data_daily`
        {base} AND date <= '{self.to_date}'
        ORDER BY date, sec_cd
        """

    def stock_financial_data(self) -> str:
        if self.mode == "daily":
            base = f"WHERE DATE(fiscal_date) >= DATE_SUB(DATE('{self.to_date}'), INTERVAL {self.lookback} DAY)"
        elif self.mode == "backfill":
            base = ""
        else:
            raise ValueError("mode must be 'daily' or 'backfill'")
        return f"""
        SELECT *
        FROM `market_data_warehouse.stock_financial_data`('{self.to_date}')
        {base}
        ORDER BY fiscal_date
        """

    def fundamental_features_stock(self) -> str:
        if self.mode == "daily":
            base = f"WHERE DATE(fiscal_date) >= DATE_SUB(DATE('{self.to_date}'), INTERVAL {self.lookback} DAY)"
        elif self.mode == "backfill":
            base = ""
        else:
            raise ValueError("mode must be 'daily' or 'backfill'")
        return f"""
        SELECT *
        FROM `market_data_warehouse.fundamental_features_stock`
        {base}
        ORDER BY fiscal_date
        """

    def stock_ohlcv(self) -> str:
        if self.mode == "daily":
            extra = f"AND DATE(date) >= DATE_SUB(DATE('{self.to_date}'), INTERVAL {self.lookback} DAY)"
        else:
            extra = ""
        return f"""
        SELECT DISTINCT
            DATE(date) AS date,
            sec_cd,
            adj_open,
            adj_high,
            adj_low,
            adj_close,
            close,
            volume,
            average,
            exchange,
            outstanding_shares
        FROM `market_data_warehouse.all_daily_prices`
        WHERE DATE(date) <= '{self.to_date}'
            AND sec_type = 'STOCK'
        {extra}
        ORDER BY date, sec_cd
        """

    def stock_info(self) -> str:
        return """
        SELECT DISTINCT
            DATE(listed_date) AS listed_date,
            sec_cd,
            floor,
            company_name,
            industry_lv1_vn AS industry_lv1,
            industry_lv2_vn AS industry_lv2,
            industry_lv3_vn AS industry_lv3,
            industry_lv4_vn AS industry_lv4,
            company_form,
            status
        FROM `market_data_warehouse.stock_agg_infos`
        WHERE type = 'STOCK'
        ORDER BY sec_cd
        """

    def get_data(self, data_name: str, **kwargs) -> pd.DataFrame:
        if not hasattr(self, data_name):
            methods = [name for name in dir(self) if not name.startswith("_")]
            raise AttributeError(f"Unknown data source '{data_name}'. Available: {methods}")
        query = getattr(self, data_name)(**kwargs)
        return pd.read_gbq(
            query=query,
            project_id=self.project_id,
            location=self.location,
            use_bqstorage_api=True,
        )


class FromCSV(DataReader):
    """Read data from local CSV files."""

    def __init__(self, path: str):
        self.path = Path(path)

    def _read(self, filename: str, **pd_kwargs) -> pd.DataFrame:
        filepath = self.path / filename
        if not filepath.exists():
            raise FileNotFoundError(f"File {filepath} not found")
        return pd.read_csv(filepath, **pd_kwargs)

    def stock_financial_data(self, **pd_kwargs) -> pd.DataFrame:
        return self._read("stock_financial_data.csv", **pd_kwargs)

    def fundamental_features_stock(self, **pd_kwargs) -> pd.DataFrame:
        return self._read("fundamental_features_stock.csv", **pd_kwargs)

    def stock_evaluation_pb(self, **pd_kwargs) -> pd.DataFrame:
        return self._read("stock_evaluation_pb.csv", **pd_kwargs)

    def fundamental_data_daily(self, **pd_kwargs) -> pd.DataFrame:
        return self._read("fundamental_data_daily.csv", **pd_kwargs)

    def stock_ohlcv(self, **pd_kwargs) -> pd.DataFrame:
        return self._read("stock_ohlcv.csv", **pd_kwargs)

    def get_data(self, data_name: str, **kwargs) -> pd.DataFrame:
        if not hasattr(self, data_name):
            methods = [name for name in dir(self) if not name.startswith("_")]
            raise AttributeError(f"Unknown data source '{data_name}'. Available: {methods}")
        return getattr(self, data_name)(**kwargs)


def main(run_date: str) -> None:
    dt.datetime.strptime(run_date, "%Y-%m-%d")

    reader = FromBigQuery(
        to_date=run_date,
        mode="backfill",
        project_id="kf-data-prod",
        location="asia-northeast1",
    )

    folder_path = Path("data") / run_date
    folder_path.mkdir(parents=True, exist_ok=True)
    print(f"Saving data into: {folder_path}")

    datasets: Iterable[str] = (
        "stock_evaluation_pb",
        "fundamental_data_daily",
        "stock_ohlcv",
        "stock_financial_data",
        "fundamental_features_stock",
    )

    for name in datasets:
        print(f"Querying {name}...")
        df = reader.get_data(name)
        output_file = folder_path / f"{name}.csv"
        print(f"Saving to {output_file}...")
        df.to_csv(output_file, index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Query and save data")
    parser.add_argument("--run_date", required=True, help="Run date (YYYY-MM-DD)")
    args = parser.parse_args()
    main(run_date=args.run_date)
