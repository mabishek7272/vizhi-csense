import numpy as np
from collections import deque

class KalmanBoxTracker(object):
    """
    This class represents the internal state of individual tracked objects observed as bbox.
    Simplified Kalman Filter (Constant Velocity Model) using pure NumPy.
    State: [x, y, s, r, vx, vy, vs]
    obs: [x, y, s, r]
    """
    count = 0
    def __init__(self, bbox):
        """
        Initialises a tracker using initial bounding box.
        """
        # Define constant velocity model
        self.state = np.zeros((7, 1))
        self.dt = 1 # time step

        # Convert bbox to [x, y, s, r]
        # x, y = center
        # s = area
        # r = aspect ratio (w/h)
        self.update_state_from_bbox(bbox)
        
        # Initial stats
        self.time_since_update = 0
        self.id = KalmanBoxTracker.count
        KalmanBoxTracker.count += 1
        self.history = []
        self.hits = 0
        self.hit_streak = 0
        self.age = 0
        
        # Covariance matrices (simplified)
        self.P = np.diag([10, 10, 10, 10, 1000, 1000, 1000]) # State covariance
        self.Q = np.eye(7) * 0.01 # Process noise
        self.R = np.eye(4) * 0.1 # Measurement noise
        
        # State Transition Matrix F
        self.F = np.eye(7)
        self.F[:4, 4:] = np.eye(4)[:, :3] # Add velocity to position
        
        # Measurement Matrix H (we observe x,y,s,r)
        self.H = np.zeros((4, 7))
        self.H[:4, :4] = np.eye(4)

    def update_state_from_bbox(self, bbox):
        x1, y1, x2, y2 = bbox
        w = x2 - x1
        h = y2 - y1
        x = x1 + w/2.
        y = y1 + h/2.
        s = w * h # scale (area)
        r = w / float(h) # ratio
        
        # Initialize velocity as 0 if this is first time
        if np.all(self.state == 0):
             self.state[:4, 0] = [x, y, s, r]
        return np.array([[x], [y], [s], [r]])

    def update(self, bbox):
        """Updates the state vector with observed bbox."""
        self.time_since_update = 0
        self.history = []
        self.hits += 1
        self.hit_streak += 1
        
        # Measurement Z
        z = self.update_state_from_bbox(bbox)
        
        # Standard Kalman Update step
        # y = z - Hx
        y = z - np.dot(self.H, self.state)
        
        # S = H P H^T + R
        S = np.dot(np.dot(self.H, self.P), self.H.T) + self.R
        
        # K = P H^T S^-1
        K = np.dot(np.dot(self.P, self.H.T), np.linalg.inv(S))
        
        # x = x + Ky
        self.state = self.state + np.dot(K, y)
        
        # P = (I - KH) P
        I = np.eye(7)
        self.P = np.dot((I - np.dot(K, self.H)), self.P)

    def predict(self):
        """Advances the state vector and returns the predicted bounding box estimate."""
        # x = Fx
        self.state = np.dot(self.F, self.state)
        
        # P = F P F^T + Q
        self.P = np.dot(np.dot(self.F, self.P), self.F.T) + self.Q
        
        self.age += 1
        if(self.time_since_update > 0):
            self.hit_streak = 0
        self.time_since_update += 1
        self.history.append(self.get_state())
        return self.history[-1]

    def get_state(self):
        """Returns the current bounding box estimate."""
        # Convert [x, y, s, r] back to [x1, y1, x2, y2]
        x, y, s, r = self.state[:4].flatten()
        w = np.sqrt(s * r)
        h = s / w
        return np.array([x - w/2., y - h/2., x + w/2., y + h/2.])


def iou(bb_test, bb_gt):
    """
    Computes Intersection over Union between two bboxes in [x1,y1,x2,y2] form.
    """
    xx1 = np.maximum(bb_test[0], bb_gt[0])
    yy1 = np.maximum(bb_test[1], bb_gt[1])
    xx2 = np.minimum(bb_test[2], bb_gt[2])
    yy2 = np.minimum(bb_test[3], bb_gt[3])
    w = np.maximum(0., xx2 - xx1)
    h = np.maximum(0., yy2 - yy1)
    wh = w * h
    o = wh / ((bb_test[2]-bb_test[0])*(bb_test[3]-bb_test[1]) + (bb_gt[2]-bb_gt[0])*(bb_gt[3]-bb_gt[1]) - wh)
    return o

class Tracker(object):
    def __init__(self, max_age=30, min_hits=3, iou_threshold=0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.trackers = []
        self.frame_count = 0

    def update(self, dets=np.empty((0, 5))):
        """
        Params:
          dets - a numpy array of detections in the format [[x1,y1,x2,y2,score],...]
        Requires: this method must be called once for each frame even with empty detections.
        Returns the a similar array, where the last column is the object ID.
        """
        self.frame_count += 1
        
        # Get predicted positions from existing trackers
        trks = np.zeros((len(self.trackers), 5))
        to_del = []
        ret = []
        
        for t, trk in enumerate(trks):
            pos = self.trackers[t].predict().flatten()
            trk[:] = [pos[0], pos[1], pos[2], pos[3], 0]
            if np.any(np.isnan(pos)):
                to_del.append(t)
                
        trks = np.ma.compress_rows(np.ma.masked_invalid(trks)) 
        for t in reversed(to_del):
            self.trackers.pop(t)
            
        matched, unmatched_dets, unmatched_trks = self.associate_detections_to_trackers(dets, trks, self.iou_threshold)

        # Update matched trackers with assigned detections
        for m in matched:
            self.trackers[m[1]].update(dets[m[0], :4])

        # Create and initialise new trackers for unmatched detections
        for i in unmatched_dets:
            trk = KalmanBoxTracker(dets[i, :4])
            self.trackers.append(trk)
            
        i = len(self.trackers)
        for trk in reversed(self.trackers):
            d = trk.get_state()
            if (trk.time_since_update < 1) and (trk.hit_streak >= self.min_hits or self.frame_count <= self.min_hits):
                ret.append(np.concatenate((d, [trk.id])).reshape(1, -1)) # + [trk.id]
            i -= 1
            # Remove dead tracklet
            if(trk.time_since_update > self.max_age):
                self.trackers.pop(i)
                
        if len(ret) > 0:
            return np.concatenate(ret)
        return np.empty((0, 5))

    def associate_detections_to_trackers(self, detections, trackers, iou_threshold):
        """
        Assigns detections to tracked object (both represented as bounding boxes)
        Linear assignment (Hungarian) is better, but greedy IoU is sufficient for 
        simple scenes and much faster/easier without scipy.
        Using a simple Greedy approach here.
        """
        if len(trackers) == 0:
            return np.empty((0, 2), dtype=int), np.arange(len(detections)), np.empty((0, 5), dtype=int)

        iou_matrix = np.zeros((len(detections), len(trackers)), dtype=np.float32)

        for d, det in enumerate(detections):
            for t, trk in enumerate(trackers):
                iou_matrix[d, t] = iou(det, trk)

        # Greedy assignment
        matched_indices = []
        unmatched_detections = set(range(len(detections)))
        unmatched_trackers = set(range(len(trackers)))
        
        # Sort by best IOU
        if min(iou_matrix.shape) > 0:
             # Get indices of maximum IOUs
             # This is a bit rough, but sufficient for strict 6fps limit
             # For a "perfect" match we'd need hungarian. 
             # Let's do a semi-greedy: Pick best match, remove row/col, repeat.
             
             # Flatten and sort
             # Actually, simple greedy: iterate detections, find best tracker > thresh.
             # But that's order dependent.
             # Better: Find global max, assign, zero out, repeat.
             
             while True:
                 if iou_matrix.size == 0: break
                 
                 # Find max
                 ind = np.unravel_index(np.argmax(iou_matrix, axis=None), iou_matrix.shape)
                 max_iou = iou_matrix[ind]
                 
                 if max_iou < iou_threshold:
                     break
                     
                 # Assign
                 d, t = ind
                 if d in unmatched_detections and t in unmatched_trackers:
                     matched_indices.append([d, t])
                     unmatched_detections.remove(d)
                     unmatched_trackers.remove(t)
                     
                     # "Zero" out this row and column so they aren't picked again
                     iou_matrix[d, :] = -1
                     iou_matrix[:, t] = -1
                 else:
                     # One of them was already taken (shouldn't happen with zeroing logic but safe guard)
                     iou_matrix[d, t] = -1
                     
        return np.array(matched_indices), np.array(list(unmatched_detections)), np.array(list(unmatched_trackers))
