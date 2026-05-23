# Trace-Driven Disk I/O Scheduling Simulator

## 👥 Team Members
* Mohamed Abdel Fattah 42210180
* Yousf Elsayed  42210110
* Omar Mahmoud 42210171
* Ahmed Faraht 42210249
* Khaled Ashraf 42210103

**Course:** Operating Systems

**Institution:** Ahram Canadian University (ACU) - Faculty of Computer Science & Information Technology

**Date:** May 23, 2026

## 📑 Executive Summary
This project aims to design and implement a modular, trace-driven Operating System simulator. Instead of relying on randomized or purely theoretical inputs, this simulator consumes real execution traces collected from the Microsoft Windows operating system to analyze File System Behavior, specifically focusing on Disk I/O Scheduling.

By utilizing the Sysinternals Process Monitor (Procmon), real-world I/O requests were captured under two distinct workloads: Application Startup and File Copying. The simulator parses these traces, abstracts the byte offsets into logical disk tracks, and replays the events using a Discrete-Event Simulation (DES) engine. The performance of standard scheduling algorithms—namely First-Come, First-Served (FCFS) and the Elevator Algorithm (SCAN)—is then quantitatively evaluated to highlight the mechanical inefficiencies of unoptimized disk access and the necessity of I/O queue management.

## ⚙️ System Architecture & Methodology
The simulator is architected into three strictly decoupled modules to ensure clean abstraction and parallel development:

* **Trace Ingestion Pipeline (trace_ingestor.py):** Real-world traces contain significant noise. This module utilizes Python's pandas library to filter raw Procmon CSV files, isolating only successful ReadFile and WriteFile operations. Using vectorized regular expressions, it extracts the raw byte Offset and Length from the trace's Detail column. To simulate mechanical head movement, these raw offsets are mathematically mapped to abstract uniform tracks (assuming a 1MB track size constraint) via integer division. Time is normalized into relative milliseconds starting from t=0.
* **Discrete-Event Dispatcher (disk_simulator.py):** Unlike a continuous tick-based loop, the simulator advances time dynamically. The EventDispatcher maintains a simulated clock and a Pending_IO_Queue. It injects trace events into the queue exactly at their historical arrival times, bridging the gap between actual system tracing and simulated mechanical processing time.
* **Algorithmic Disk Controller:** The core engine calculates the simulated elapsed time required to service a request based on the physical seek distance. The formula applied is:
  `Seek Time = |Target Track - Current Head Position| × Seek Rate Constant`

## 🧠 Algorithmic Analysis

### 1. First-Come, First-Served (FCFS)
FCFS is the theoretical baseline. It processes requests in the exact temporal order they arrive in the queue. While mathematically fair and immune to starvation, FCFS is entirely oblivious to the spatial locality of the data. In workloads with scattered requests, FCFS leads to extreme Mechanical Thrashing, where the disk head sweeps wildly back and forth across the platters, resulting in catastrophic seek times.

### 2. The Elevator Algorithm (SCAN)
SCAN mitigates the mechanical thrashing inherent in FCFS. The simulated disk head sweeps continuously in one direction (e.g., ascending tracks), servicing all pending requests in its path. Once it reaches the highest requested track in that direction, it reverses and services requests on the way down. This bounds the maximum wait time, eliminates starvation, and clusters geographically close requests, significantly increasing overall throughput.

### 3. Shortest Seek Time First (SSTF) & C-SCAN
*Note: Implemented in the codebase but omitted from the primary visual analysis.* SSTF greedily selects the closest track, minimizing average seek time but introducing the risk of severe starvation for outer tracks. C-SCAN improves upon SCAN by restricting service to a single direction and wrapping around, providing a more uniform wait-time variance.

## 📊 Performance Evaluation

### FCFS Performance Analysis
![Disk Scheduling Performance: FCFS Algorithm](FCFS.png)
*Figure 1: FCFS trajectory (left) and Wait Time Distribution (right).*

When simulating the FCFS algorithm, the Head Movement Trajectory plot reveals a highly erratic, sawtooth-like pattern. The disk head frequently jumps across the entire track space (e.g., moving from Track 500 to 200, then leaping to 800). This excessive movement directly impacts the Wait Time Distribution. The histogram shows a long-tail distribution where many requests suffer from severe latency, pushing the total simulation completion time significantly higher.

### SCAN Performance Analysis
![Disk Scheduling Performance: SCAN Algorithm](SCAN.png)
*Figure 2: SCAN trajectory (left) and Wait Time Distribution (right).*

Applying the SCAN algorithm to the identical dataset yields drastically improved results. The trajectory plot demonstrates a clean, geometric path as the head smoothly traverses in one direction before reversing. This spatial awareness drastically reduces the Total Seek Distance. Consequently, the Wait Time histogram compresses tightly to the left; the maximum wait time is effectively cut in half compared to FCFS, and the variance between request latencies is highly stabilized.

## 🔬 Observations from Real Workloads

### 1. The "Application Startup" Workload Profile
Launching a heavy application (like a web browser or an IDE) triggers a highly randomized, bursty I/O storm. The OS requests hundreds of small, scattered files—DLLs, configuration registries, and execution manifests—almost simultaneously.

**Observation:** In this environment, FCFS completely fails, succumbing to severe mechanical thrashing. SCAN, however, excels by grouping these scattered concurrent requests based on track proximity, proving that OS-level disk scheduling is strictly mandatory for randomized workloads.

### 2. The "File Copy" Workload Profile
Copying a massive, contiguous dataset generates a sequential I/O signature.

**Observation:** When processing this trace, the performance delta between FCFS and SCAN shrinks remarkably. Because the requests are naturally sequential, the disk head moves linearly by default. Furthermore, the native Windows Cache Manager and I/O subsystem often coalesce these requests before they even reach the mechanical layer. Thus, for purely sequential transfers, basic FIFO logic is nearly as efficient as advanced scheduling.

## 🚀 Conclusion & Future Work
This trace-driven simulation successfully demonstrates the critical necessity of Disk I/O scheduling in operating systems. By utilizing real Windows Procmon traces, we proved that the SCAN algorithm provides superior mechanical efficiency and predictable wait times compared to the baseline FCFS, particularly during randomized, high-density I/O operations like application initialization.

**Future Extensibility (The Shift to SSDs):**
If this simulator were to be adapted for modern Solid-State Drives (SSDs), the concept of mechanical "Seek Time" and "Tracks" would become obsolete, as SSDs have no moving parts. However, a future iteration of this simulator would need to model the Flash Translation Layer (FTL). Instead of tracking head movement, the simulator would need to account for Page Read/Write latencies, Block Erase penalties, and the overhead of background Garbage Collection and Wear Leveling, representing a paradigm shift in OS storage management.
