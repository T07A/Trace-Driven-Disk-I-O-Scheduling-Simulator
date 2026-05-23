import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from typing import List, Dict

def generate_dashboard(output_log: List[Dict], algorithm_name: str) -> None:
    """
    Generates a professional two-panel dashboard visualizing disk simulation results.
    
    Args:
        output_log: List of dictionaries representing the completed request log.
                    Expected keys: arrival_time, start_time, completion_time, target_track.
        algorithm_name: Name of the scheduling algorithm used (e.g., 'FCFS', 'SCAN').
    """
    if not output_log:
        print("No data to visualize.")
        return
        
    # Convert log to pandas DataFrame for easier data manipulation
    df = pd.DataFrame(output_log)
    
    # Calculate Wait Time: The time a request spent in the queue before being serviced
    df['wait_time'] = df['start_time'] - df['arrival_time']
    
    # --- Aesthetics Setup ---
    # Set professional aesthetics suitable for an academic paper
    sns.set_theme(style="whitegrid", context="paper")
    plt.rcParams.update({
        'font.family': 'serif',
        'axes.titlesize': 14,
        'axes.labelsize': 12,
        'xtick.labelsize': 10,
        'ytick.labelsize': 10,
        'legend.fontsize': 11,
        'figure.titlesize': 16
    })

    # Create a figure with 2 side-by-side subplots
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(f"Disk Scheduling Performance: {algorithm_name} Algorithm", y=1.05)

    # --- Chart 1: Head Movement Trajectory ---
    ax1 = axes[0]
    
    # Sort by start_time to properly trace the chronological path of the disk head
    df_sorted = df.sort_values('start_time')
    
    # Use plt.step to show the sharp transitions (where='post' extends the horizontal line until the next step)
    ax1.step(df_sorted['start_time'], df_sorted['target_track'], where='post', 
             color='#1f77b4', linewidth=2, label='Disk Head Path')
             
    # Overlay the actual serviced points
    ax1.plot(df_sorted['start_time'], df_sorted['target_track'], 'o', 
             color='#d62728', markersize=5, label='Request Serviced')

    ax1.set_title("Head Movement Trajectory")
    ax1.set_xlabel("Simulated Time (ms)")
    ax1.set_ylabel("Track Number")
    ax1.legend(loc='best')
    # Customize gridlines for readability
    ax1.grid(True, linestyle='--', alpha=0.7)

    # --- Chart 2: Wait Time Analysis ---
    ax2 = axes[1]
    
    # Use seaborn's histplot with a Kernel Density Estimate (KDE) to show the distribution smoothly
    sns.histplot(data=df, x='wait_time', kde=True, ax=ax2, 
                 color='#2ca02c', edgecolor='black', alpha=0.6,
                 label='Wait Time Frequency')

    ax2.set_title("Wait Time Distribution")
    ax2.set_xlabel("Wait Time (ms)")
    ax2.set_ylabel("Count")
    ax2.legend(loc='best')

    # Adjust layout and render
    plt.tight_layout()
    plt.show()

# --- Example Runner ---
if __name__ == "__main__":
    # Dummy data using the FCFS output from the simulation module
    dummy_log = [
        {'req_id': 0, 'arrival_time': 0.0, 'start_time': 0.0, 'completion_time': 51.0, 'target_track': 500},
        {'req_id': 1, 'arrival_time': 5.0, 'start_time': 51.0, 'completion_time': 82.0, 'target_track': 200},
        {'req_id': 2, 'arrival_time': 10.0, 'start_time': 82.0, 'completion_time': 143.0, 'target_track': 800},
        {'req_id': 3, 'arrival_time': 12.0, 'start_time': 143.0, 'completion_time': 209.0, 'target_track': 150}
    ]
    
    print("Generating visualization dashboard...")
    generate_dashboard(dummy_log, "FCFS")
