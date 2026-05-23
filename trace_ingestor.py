import pandas as pd
import numpy as np

TRACK_SIZE = 1048576  # 1MB in bytes

def ingest_procmon_trace(filepath: str) -> pd.DataFrame:
    """
    Ingests a Sysinternals Procmon CSV trace file and extracts Disk I/O operations
    (ReadFile, WriteFile) for use in a trace-driven Disk I/O simulator.
    
    Args:
        filepath: Path to the Procmon CSV trace file.
        
    Returns:
        pd.DataFrame: A cleaned DataFrame with columns: 
                      [arrival_time, pid, operation, Target_Track, length]
    """
    # 1. Read the CSV file
    # We specify usecols to load only the necessary columns, saving memory and time.
    usecols = ['Time of Day', 'PID', 'Operation', 'Result', 'Detail']
    
    try:
        df = pd.read_csv(filepath, usecols=usecols)
    except Exception as e:
        raise ValueError(f"Failed to read CSV file: {e}")
        
    # 2. Filter rows: Operation is ReadFile or WriteFile AND Result is SUCCESS
    mask = df['Operation'].isin(['ReadFile', 'WriteFile']) & (df['Result'] == 'SUCCESS')
    df = df[mask].copy()
    
    # Return early if dataframe is empty after filtering
    if df.empty:
        return pd.DataFrame(columns=['arrival_time', 'pid', 'operation', 'Target_Track', 'length'])
        
    # 3. Extract Offset and Length from 'Detail' column using vectorized regex
    # Example Detail string: 'Offset: 983,040, Length: 65,536'
    # We use regex capture groups to extract the numbers, accounting for commas.
    extracted = df['Detail'].str.extract(r'Offset:\s*([\d,]+).*Length:\s*([\d,]+)')
    
    # Remove commas and convert to float
    df['Offset'] = extracted[0].str.replace(',', '').astype(float)
    df['length'] = extracted[1].str.replace(',', '').astype(float)
    
    # 4. Drop rows where Offset or Length could not be parsed or are equal to 0
    # notna() handles parsing failures (which become NaN), and > 0 filters out 0 and negatives.
    valid_mask = df['Offset'].notna() & df['length'].notna() & (df['Offset'] > 0) & (df['length'] > 0)
    df = df[valid_mask].copy()
    
    if df.empty:
        return pd.DataFrame(columns=['arrival_time', 'pid', 'operation', 'Target_Track', 'length'])
        
    # 5. Create 'Target_Track' column
    # Floor division by TRACK_SIZE (1MB) to determine the track index, then cast to integer.
    df['Target_Track'] = (df['Offset'] // TRACK_SIZE).astype(int)
    
    # 6. Normalize 'Time of Day' to relative milliseconds ('arrival_time')
    # Convert 'Time of Day' strings to pandas datetime objects
    df['time_parsed'] = pd.to_datetime(df['Time of Day'])
    
    # Sort chronologically to ensure the events are in exact temporal order 
    # and the first event is genuinely the earliest.
    df = df.sort_values('time_parsed')
    
    # Calculate the difference in milliseconds relative to the very first event
    t0 = df['time_parsed'].iloc[0]
    df['arrival_time'] = (df['time_parsed'] - t0).dt.total_seconds() * 1000.0
    
    # 7. Rename to required output casing and select final columns
    df = df.rename(columns={'PID': 'pid', 'Operation': 'operation'})
    final_cols = ['arrival_time', 'pid', 'operation', 'Target_Track', 'length']
    
    return df[final_cols].reset_index(drop=True)
