import pandas as pd
from typing import List, Dict, Callable

class DiskController:
    """
    Simulates the physical disk head, tracking its current position and movement time.
    """
    def __init__(self, max_tracks: int = 1000):
        self.current_track = 0
        self.SEEK_RATE_MS = 0.1  # Time taken to move one track
        self.max_tracks = max_tracks
        # Track direction for SCAN algorithm (1 for increasing tracks, -1 for decreasing)
        self.direction = 1 

    def process(self, target_track: int) -> float:
        """
        Calculates the time taken to service the request and updates disk state.
        Total Time = seek_time + constant transfer time (1ms).
        """
        seek_time = abs(target_track - self.current_track) * self.SEEK_RATE_MS
        total_time = seek_time + 1.0  # 1ms constant transfer time
        
        # Update direction if the head actually moved
        if target_track > self.current_track:
            self.direction = 1
        elif target_track < self.current_track:
            self.direction = -1
            
        self.current_track = target_track
        return total_time

class Schedulers:
    """
    Provides selection algorithms for pulling the next request from the Pending I/O Queue.
    Each strategy takes the queue, current_track, and disk direction, and returns the index to pop.
    """
    @staticmethod
    def fcfs(queue: List[Dict], current_track: int, direction: int) -> int:
        """First-Come, First-Served: Picks the oldest request in the queue (index 0)."""
        return 0

    @staticmethod
    def sstf(queue: List[Dict], current_track: int, direction: int) -> int:
        """Shortest Seek Time First: Picks the request closest to the current track."""
        best_idx = 0
        min_dist = float('inf')
        for i, req in enumerate(queue):
            dist = abs(req['target_track'] - current_track)
            if dist < min_dist:
                min_dist = dist
                best_idx = i
        return best_idx

    @staticmethod
    def scan(queue: List[Dict], current_track: int, direction: int) -> int:
        """
        Elevator Algorithm (SCAN): Services requests in the current direction.
        If no requests exist in the current direction, it reverses direction.
        """
        def get_closest_in_direction(dir_val: int):
            closest_idx = -1
            min_dist = float('inf')
            for i, req in enumerate(queue):
                # Check if request is in the path of the current direction
                if (dir_val == 1 and req['target_track'] >= current_track) or \
                   (dir_val == -1 and req['target_track'] <= current_track):
                    dist = abs(req['target_track'] - current_track)
                    if dist < min_dist:
                        min_dist = dist
                        closest_idx = i
            return closest_idx

        # Try current direction
        idx = get_closest_in_direction(direction)
        if idx != -1:
            return idx
            
        # If no requests in current direction, flip direction and search again
        return get_closest_in_direction(-1 * direction)

    @staticmethod
    def c_scan(queue: List[Dict], current_track: int, direction: int) -> int:
        """
        Circular SCAN (C-SCAN): Always scans in one direction (increasing).
        If it reaches the highest requested track, it wraps around to the lowest track request.
        """
        closest_idx = -1
        min_dist = float('inf')
        
        # Look for the closest request ahead of the current track
        for i, req in enumerate(queue):
            if req['target_track'] >= current_track:
                dist = req['target_track'] - current_track
                if dist < min_dist:
                    min_dist = dist
                    closest_idx = i
                    
        if closest_idx != -1:
            return closest_idx
            
        # Wrap around: find the absolute lowest track request in the queue
        lowest_track = float('inf')
        lowest_idx = 0
        for i, req in enumerate(queue):
            if req['target_track'] < lowest_track:
                lowest_track = req['target_track']
                lowest_idx = i
        return lowest_idx

class EventDispatcher:
    """
    Manages the discrete-event simulation loop, moving time forward and dispatching I/O requests.
    """
    def __init__(self, df: pd.DataFrame, disk: DiskController):
        self.simulation_clock = 0.0
        self.pending_queue = []
        self.completed_logs = []
        self.disk = disk
        
        # Parse the dataframe into a list of dictionaries for easier queue manipulation
        self.requests = df.to_dict('records')
        # Pre-process field names to ensure consistency and tag original index
        for i, r in enumerate(self.requests):
            r['req_id'] = i
            r['target_track'] = r['Target_Track']  # Normalize the casing
            
        # Ensure chronological order by arrival time
        self.requests.sort(key=lambda x: x['arrival_time'])

    def run(self, strategy: Callable) -> List[Dict]:
        """
        Runs the discrete-event simulation using the provided scheduling strategy.
        """
        req_idx = 0
        total_reqs = len(self.requests)
        
        # The loop runs until all incoming requests are dispatched AND the queue is empty
        while req_idx < total_reqs or self.pending_queue:
            # 1. Pull newly arrived requests into the pending queue based on the current clock
            while req_idx < total_reqs and self.requests[req_idx]['arrival_time'] <= self.simulation_clock:
                self.pending_queue.append(self.requests[req_idx])
                req_idx += 1
                
            # 2. If the queue is empty, the disk is idle. Fast-forward clock to the next arrival.
            if not self.pending_queue:
                if req_idx < total_reqs:
                    self.simulation_clock = self.requests[req_idx]['arrival_time']
                continue
                
            # 3. Disk is 'idle' and queue has items. Apply algorithm to pick the next target.
            chosen_idx = strategy(self.pending_queue, self.disk.current_track, self.disk.direction)
            current_req = self.pending_queue.pop(chosen_idx)
            
            # 4. Process the request
            start_time = self.simulation_clock
            time_taken = self.disk.process(current_req['target_track'])
            
            # Advance simulation clock by the processing time
            self.simulation_clock += time_taken
            completion_time = self.simulation_clock
            
            # 5. Log the finished request to our output list
            self.completed_logs.append({
                'req_id': current_req['req_id'],
                'arrival_time': current_req['arrival_time'],
                'start_time': start_time,
                'completion_time': completion_time,
                'target_track': current_req['target_track']
            })
            
        return self.completed_logs

# --- Example Runner ---
if __name__ == "__main__":
    # Create a dummy DataFrame to demonstrate execution.
    # In a real scenario, this comes from trace_ingestor.ingest_procmon_trace()
    dummy_data = {
        'arrival_time': [0.0, 5.0, 10.0, 12.0],
        'pid': [100, 100, 200, 200],
        'operation': ['ReadFile', 'WriteFile', 'ReadFile', 'WriteFile'],
        'Target_Track': [500, 200, 800, 150],
        'length': [4096, 8192, 4096, 4096]
    }
    df = pd.DataFrame(dummy_data)
    
    print("Initializing Simulator...")
    disk = DiskController(max_tracks=1000)
    dispatcher = EventDispatcher(df, disk)
    
    print("Running with FCFS strategy...")
    # Pass the Schedulers.fcfs method as the strategy
    results = dispatcher.run(Schedulers.fcfs)
    
    # Convert results back to a DataFrame for nice formatting
    results_df = pd.DataFrame(results)
    print("\nSimulation Results:")
    print(results_df.to_string(index=False))
