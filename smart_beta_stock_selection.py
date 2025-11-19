"""
Smart Beta Stock Selection Pipeline
Based on criteria from smart_beta.md

This script implements the stock filtering logic using fundamental features.
Price/OHLCV data integration is prepared but requires external input.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')


class SmartBetaStockSelector:
    """
    Implements the Smart Beta stock selection criteria.
    
    Selection Criteria (FILTER 1):
    - Min Trade Value LM: ≥ 0.0015 (requires price data)
    - YOC3Y_A (Yield on Cash 3Y Average): ≥ 0.0100
    - Revenue3YG (Revenue 3Y Growth): any
    - OCF3Y_A (Operating Cash Flow 3Y Average): any
    - PE (Price to Earnings): 0 ≤ PE < 15
    - Debt3YG (Debt 3Y Growth): < 0 (decreasing debt)
    - 3Y_AFCFOE (3Y Avg Financial CF / Equity): < 0.1
    - SE12QG (Shareholder Equity 12Q Growth): < 1.0
    - IPO3Y: = 1 (listed > 3 years)
    
    FILTER 2 (Post-selection):
    - Out criteria: PNL < -0.2 (drop if price dropped > 20%)
    
    Constraints:
    - Target exchanges: HSX, HNX
    - Blacklist: ROS, FLC, HAI, GAB, ITA, DLG
    - Portfolio size: 5-10 stocks
    """
    
    BLACKLIST = ['ROS', 'FLC', 'HAI', 'GAB', 'ITA', 'DLG']
    TARGET_EXCHANGES = ['HOSE', 'HNX']  # Note: CSV uses 'HOSE' not 'HSX'
    
    def __init__(self, fundamental_csv_path: str):
        """Initialize with path to fundamental features CSV."""
        self.fundamental_csv_path = fundamental_csv_path
        self.df = None
        self.latest_date = None
        
    def load_data(self) -> pd.DataFrame:
        """Load and perform initial cleaning of fundamental data."""
        print("Loading fundamental data...")
        
        # Read CSV with proper handling of quoted fields and encoding
        self.df = pd.read_csv(
            self.fundamental_csv_path,
            encoding='utf-8',
            quotechar='"',
            low_memory=False
        )
        
        print(f"Loaded {len(self.df)} rows, {len(self.df.columns)} columns")
        
        # Convert fiscal_date to datetime
        self.df['fiscal_date'] = pd.to_datetime(self.df['fiscal_date'])
        self.df['listed_date'] = pd.to_datetime(self.df['listed_date'], errors='coerce')
        
        # Get latest fiscal date
        self.latest_date = self.df['fiscal_date'].max()
        print(f"Latest fiscal_date in dataset: {self.latest_date}")
        
        return self.df
    
    def clean_data(self) -> pd.DataFrame:
        """Apply data quality filters."""
        print("\nApplying data quality filters...")
        initial_count = len(self.df)
        
        # Remove rows with all-zero fundamentals (placeholder/pre-listing data)
        key_cols = ['total_asset', 'owner_equity', 'net_sales_ttm']
        self.df = self.df[
            (self.df[key_cols].sum(axis=1) > 0)
        ].copy()
        print(f"Removed {initial_count - len(self.df)} all-zero rows")
        
        # Remove negative or invalid equity/assets
        self.df = self.df[
            (self.df['owner_equity'] > 0) &
            (self.df['total_asset'] > 0)
        ].copy()
        print(f"Kept {len(self.df)} rows with positive equity & assets")
        
        # Remove banks/insurance if not handling separately
        # (Can be toggled based on whether factors are adjusted for financials)
        # self.df = self.df[~self.df['company_form'].isin(['BANK', 'INSURANCE'])].copy()
        
        return self.df
    
    def get_latest_fundamentals(self) -> pd.DataFrame:
        """Get most recent fundamental data for each stock."""
        print("\nExtracting latest fundamentals per stock...")
        
        # Sort by date and get latest for each sec_cd
        self.df = self.df.sort_values(['sec_cd', 'fiscal_date'])
        latest_df = self.df.groupby('sec_cd').last().reset_index()
        
        print(f"Latest fundamentals for {len(latest_df)} unique stocks")
        
        return latest_df
    
    def compute_ipo_3y(self, df: pd.DataFrame, reference_date: Optional[datetime] = None) -> pd.DataFrame:
        """
        IPO3Y: 1 if listed > 3 years ago, else 0
        
        Args:
            reference_date: Date to calculate from (default: latest fiscal_date)
        """
        if reference_date is None:
            reference_date = df['fiscal_date'].max()
        
        three_years_ago = reference_date - timedelta(days=3*365)
        
        df['IPO_3Y'] = (df['listed_date'] <= three_years_ago).astype(int)
        df['IPO_3Y'] = df['IPO_3Y'].fillna(0).astype(int)
        
        print(f"IPO_3Y: {df['IPO_3Y'].sum()} stocks listed > 3 years ago")
        
        return df
    
    def compute_yoc3y(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        YOC3Y_A = Avg(3 years dividends paid / (shares outstanding × avg close price in month))
        
        Note: Requires historical dividend and price data.
        For now, we approximate with available dividend_ttm and outstanding_shares.
        This is a PLACEHOLDER that needs price data integration.
        """
        # Placeholder: Use dividend_ttm as proxy
        # Proper implementation requires 3-year dividend history + monthly price averages
        
        # For now, compute a simple dividend yield proxy if we had current price
        # YOC3Y_A ≈ dividend_ttm / (outstanding_shares × current_price)
        
        df['YOC3Y_A_proxy'] = np.nan  # Will be computed when price data available
        
        print("YOC3Y_A: Placeholder created (requires price data)")
        
        return df
    
    def compute_revenue_3yg(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Revenue3YG = (NetRevenue(Year2) / NetRevenue(Year0)) - 1
        
        Uses net_sales_ttm_growth as proxy if available, or requires historical data.
        """
        # If net_sales_ttm_growth represents YoY growth, we can approximate
        # 3-year CAGR, but ideally need 3 years of historical net_sales
        
        # For now, use net_sales_ttm_growth as proxy (acknowledging it's only 1Y)
        if 'net_sales_ttm_growth' in df.columns:
            df['REVENUE_3YG'] = df['net_sales_ttm_growth']
            print(f"REVENUE_3YG: Using net_sales_ttm_growth as proxy (mean: {df['REVENUE_3YG'].mean():.2%})")
        else:
            df['REVENUE_3YG'] = np.nan
            print("REVENUE_3YG: Column not available")
        
        return df
    
    def compute_ocf_3ya(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        OCF3Y_A = 3-Year Average Operating Cash Flow
        
        Uses cfo_ttm as proxy (trailing 12 months).
        Proper implementation needs 3 years of quarterly data.
        """
        if 'cfo_ttm' in df.columns:
            df['OCF3Y_A'] = df['cfo_ttm']  # Proxy with TTM
            print(f"OCF3Y_A: Using cfo_ttm as proxy (mean: {df['OCF3Y_A'].mean():,.0f})")
        else:
            df['OCF3Y_A'] = np.nan
            print("OCF3Y_A: Column not available")
        
        return df
    
    def compute_pe(self, df: pd.DataFrame, price_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        PE = Current Stock Price / Earnings Per Share
        
        Args:
            price_data: DataFrame with columns [sec_cd, close_price]
        """
        if price_data is not None:
            # Merge with price data
            df = df.merge(price_data[['sec_cd', 'close_price']], on='sec_cd', how='left')
            df['PE'] = df['close_price'] / df['eps']
        else:
            # Placeholder without price data
            df['PE'] = np.nan
            print("PE: Placeholder created (requires price data)")
        
        return df
    
    def compute_debt_3yg(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Debt3YG = (Debt(Year2) / Debt(Year0)) - 1
        
        Uses liabilities as proxy for debt.
        Proper implementation needs 3 years of historical liabilities data.
        """
        # Placeholder: Would need historical data to compute true 3Y growth
        # For now, create placeholder
        
        df['DEBT_3YG'] = np.nan  # Requires time-series calculation
        print("DEBT_3YG: Placeholder created (requires historical data)")
        
        return df
    
    def compute_3y_afcfoe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        3Y_AFCFOE = 3-Year Average Financial Cash Flow / Shareholders Equity
        
        Note: Financial cash flow typically includes dividends paid, debt issuance/repayment.
        This is not directly in the fundamental_features CSV.
        """
        # Placeholder: Requires financial cash flow data
        df['3Y_AFCFOE'] = np.nan
        print("3Y_AFCFOE: Placeholder created (requires financial CF data)")
        
        return df
    
    def compute_se12qg(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        SE12QG = (ShareholdersEquity(Quarter T+12) / ShareholdersEquity(Quarter T)) - 1
        
        Requires quarterly time series data.
        """
        # Placeholder: Requires 12-quarter historical data
        df['SE12QG'] = np.nan
        print("SE12QG: Placeholder created (requires quarterly time series)")
        
        return df
    
    def compute_all_factors(self, df: pd.DataFrame, 
                           price_data: Optional[pd.DataFrame] = None,
                           reference_date: Optional[datetime] = None) -> pd.DataFrame:
        """Compute all selection factors."""
        print("\n" + "="*60)
        print("COMPUTING SELECTION FACTORS")
        print("="*60)
        
        df = self.compute_ipo_3y(df, reference_date)
        df = self.compute_yoc3y(df)
        df = self.compute_revenue_3yg(df)
        df = self.compute_ocf_3ya(df)
        df = self.compute_pe(df, price_data)
        df = self.compute_debt_3yg(df)
        df = self.compute_3y_afcfoe(df)
        df = self.compute_se12qg(df)
        
        return df
    
    def apply_filter_1(self, df: pd.DataFrame, 
                      strict_mode: bool = False) -> pd.DataFrame:
        """
        Apply FILTER 1 criteria.
        
        Args:
            strict_mode: If True, require all factors. If False, apply only available factors.
        """
        print("\n" + "="*60)
        print("APPLYING FILTER 1")
        print("="*60)
        
        initial_count = len(df)
        
        # Blacklist
        df = df[~df['sec_cd'].isin(self.BLACKLIST)].copy()
        print(f"✓ Blacklist removed: {initial_count - len(df)} stocks")
        
        # Exchange filter
        df = df[df['exchange'].isin(self.TARGET_EXCHANGES)].copy()
        print(f"✓ Exchange filter (HOSE/HNX): {len(df)} stocks remaining")
        
        # IPO3Y = 1 (must be listed > 3 years)
        df = df[df['IPO_3Y'] == 1].copy()
        print(f"✓ IPO_3Y = 1: {len(df)} stocks remaining")
        
        # Filters that can be applied with current data
        
        # PE: 0 ≤ PE < 15 (when available)
        if 'PE' in df.columns and df['PE'].notna().any():
            df = df[(df['PE'] >= 0) & (df['PE'] < 15)].copy()
            print(f"✓ PE filter (0 ≤ PE < 15): {len(df)} stocks remaining")
        else:
            print("⚠ PE filter skipped (no price data)")
        
        # YOC3Y_A ≥ 0.01 (when available)
        if 'YOC3Y_A_proxy' in df.columns and df['YOC3Y_A_proxy'].notna().any():
            df = df[df['YOC3Y_A_proxy'] >= 0.01].copy()
            print(f"✓ YOC3Y_A ≥ 0.01: {len(df)} stocks remaining")
        else:
            print("⚠ YOC3Y_A filter skipped (no price data)")
        
        # DEBT_3YG < 0 (when available)
        if 'DEBT_3YG' in df.columns and df['DEBT_3YG'].notna().any():
            df = df[df['DEBT_3YG'] < 0].copy()
            print(f"✓ DEBT_3YG < 0: {len(df)} stocks remaining")
        else:
            print("⚠ DEBT_3YG filter skipped (requires historical data)")
        
        # 3Y_AFCFOE < 0.1 (when available)
        if '3Y_AFCFOE' in df.columns and df['3Y_AFCFOE'].notna().any():
            df = df[df['3Y_AFCFOE'] < 0.1].copy()
            print(f"✓ 3Y_AFCFOE < 0.1: {len(df)} stocks remaining")
        else:
            print("⚠ 3Y_AFCFOE filter skipped (requires financial CF data)")
        
        # SE12QG < 1.0 (when available)
        if 'SE12QG' in df.columns and df['SE12QG'].notna().any():
            df = df[df['SE12QG'] < 1.0].copy()
            print(f"✓ SE12QG < 1.0: {len(df)} stocks remaining")
        else:
            print("⚠ SE12QG filter skipped (requires quarterly data)")
        
        # Min Trade Value ≥ 0.0015 (requires price/volume data)
        print("⚠ Min Trade Value filter skipped (requires OHLCV data)")
        
        print(f"\n{'='*60}")
        print(f"FILTER 1 RESULT: {len(df)} stocks passed")
        print(f"{'='*60}")
        
        return df
    
    def apply_filter_2(self, df: pd.DataFrame, 
                      price_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Apply FILTER 2: Remove stocks with PNL < -0.2
        
        PNL = (Latest Price / Open Price) - 1
        
        Args:
            price_data: DataFrame with columns [sec_cd, close_price, open_price]
        """
        print("\n" + "="*60)
        print("APPLYING FILTER 2")
        print("="*60)
        
        if price_data is not None and 'open_price' in price_data.columns:
            df = df.merge(
                price_data[['sec_cd', 'close_price', 'open_price']], 
                on='sec_cd', 
                how='left',
                suffixes=('', '_f2')
            )
            
            df['PNL'] = (df['close_price'] / df['open_price']) - 1
            
            initial_count = len(df)
            df = df[df['PNL'] >= -0.2].copy()
            
            print(f"✓ PNL ≥ -0.2: Removed {initial_count - len(df)} stocks with >20% drawdown")
            print(f"  Final count: {len(df)} stocks")
        else:
            print("⚠ FILTER 2 skipped (requires OHLCV data with open_price)")
        
        return df
    
    def rank_and_select(self, df: pd.DataFrame, 
                       n_stocks: int = 10,
                       weighting: str = 'equal') -> pd.DataFrame:
        """
        Rank stocks and select top N for portfolio.
        
        Args:
            n_stocks: Number of stocks to select (5-10 recommended)
            weighting: 'equal' or 'industry_mktcap'
        """
        print("\n" + "="*60)
        print(f"RANKING & SELECTION (Top {n_stocks} stocks)")
        print("="*60)
        
        if len(df) == 0:
            print("⚠ No stocks available for selection")
            return df
        
        # Create a composite score based on available factors
        # Higher scores are better
        
        df['composite_score'] = 0.0
        
        # Quality factors (higher is better)
        if 'roe' in df.columns and df['roe'].notna().any():
            df['composite_score'] += df['roe'].fillna(0) * 10  # Weight ROE
        
        if 'roa' in df.columns and df['roa'].notna().any():
            df['composite_score'] += df['roa'].fillna(0) * 10  # Weight ROA
        
        if 'gross_margin_ratio' in df.columns and df['gross_margin_ratio'].notna().any():
            df['composite_score'] += df['gross_margin_ratio'].fillna(0) * 5
        
        # Growth factors (higher is better)
        if 'REVENUE_3YG' in df.columns and df['REVENUE_3YG'].notna().any():
            df['composite_score'] += df['REVENUE_3YG'].fillna(0) * 5
        
        if 'net_profit_ttm_growth' in df.columns and df['net_profit_ttm_growth'].notna().any():
            df['composite_score'] += df['net_profit_ttm_growth'].fillna(0) * 5
        
        # Cash flow (higher is better)
        if 'OCF3Y_A' in df.columns and df['OCF3Y_A'].notna().any():
            # Normalize by total assets
            ocf_normalized = (df['OCF3Y_A'] / df['total_asset']).fillna(0)
            df['composite_score'] += ocf_normalized * 10
        
        # F-Score (higher is better)
        if 'fscore' in df.columns and df['fscore'].notna().any():
            df['composite_score'] += df['fscore'].fillna(0)
        
        # Leverage penalty (lower debt is better)
        if 'debt_over_equity' in df.columns and df['debt_over_equity'].notna().any():
            # Penalize high leverage
            df['composite_score'] -= df['debt_over_equity'].fillna(1) * 0.5
        
        # Sort by composite score
        df = df.sort_values('composite_score', ascending=False)
        
        # Select top N
        selected = df.head(n_stocks).copy()
        
        print(f"\nTop {len(selected)} stocks selected:")
        print(selected[['sec_cd', 'exchange', 'composite_score', 'roe', 'roa', 
                       'net_profit_ttm_growth', 'debt_over_equity']].to_string())
        
        # Compute weights
        if weighting == 'equal':
            selected['weight'] = 1.0 / len(selected)
            print(f"\nWeighting: Equal-weighted ({1/len(selected):.2%} each)")
        else:
            # Industry market cap weighting would require market cap data
            print(f"\n⚠ Industry MktCap weighting requires market cap data, using equal-weight")
            selected['weight'] = 1.0 / len(selected)
        
        return selected
    
    def run_selection(self, 
                     reference_date: Optional[datetime] = None,
                     price_data: Optional[pd.DataFrame] = None,
                     n_stocks: int = 10,
                     weighting: str = 'equal') -> pd.DataFrame:
        """
        Run the complete stock selection pipeline.
        
        Args:
            reference_date: Reference date for selection (default: latest in data)
            price_data: Optional price data DataFrame
            n_stocks: Number of stocks to select
            weighting: Weighting method
        
        Returns:
            DataFrame with selected stocks and weights
        """
        print("\n" + "="*60)
        print("SMART BETA STOCK SELECTION PIPELINE")
        print("="*60)
        
        # Load and clean
        self.load_data()
        self.clean_data()
        df = self.get_latest_fundamentals()
        
        # Compute factors
        df = self.compute_all_factors(df, price_data, reference_date)
        
        # Apply filters
        df = self.apply_filter_1(df)
        df = self.apply_filter_2(df, price_data)
        
        # Select and weight
        selected = self.rank_and_select(df, n_stocks, weighting)
        
        return selected


def main():
    """Example usage of the stock selector."""
    
    # Initialize selector
    selector = SmartBetaStockSelector(
        fundamental_csv_path='fundamental_features_stock(in).csv'
    )
    
    # Run selection
    # Note: Without price data, many filters will be skipped
    selected_stocks = selector.run_selection(
        n_stocks=10,
        weighting='equal'
    )
    
    # Export results
    if len(selected_stocks) > 0:
        output_file = 'smart_beta_selected_stocks.csv'
        selected_stocks[['sec_cd', 'exchange', 'weight', 'composite_score', 
                        'roe', 'roa', 'fscore', 'debt_over_equity']].to_csv(
            output_file, index=False
        )
        print(f"\n✓ Selected stocks exported to {output_file}")
    else:
        print("\n⚠ No stocks selected")


if __name__ == "__main__":
    main()
