import numpy as np
from datetime import datetime
import time

class LeakPredictor:
    def _init_(self):
        self.prediction_history = {
            'timestamps': [],
            'probabilities': []
        }

        self.weights = {
            'sound_moisture': 0.4,
            'pressure_drop': 0.35,
            'flow_sound': 0.25
        }

        self.min_weights = {
            'sound_moisture': 0.2,
            'pressure_drop': 0.2,
            'flow_sound': 0.1
        }

        self.last_training_time = 0
        self.training_interval = 300

        self.baseline_temp = None
        self.baseline_pressure = None

        self.smoothing_window = 5

        self.confirmed_data = []

    def _smooth(self, values):
        if not values:
            return 0.0
        if len(values) < self.smoothing_window:
            return values[-1]
        return sum(values[-self.smoothing_window:]) / self.smoothing_window

    def predict(self, recent_data):
        if not recent_data:
            return 0.0

        readings = {}
        for entry in recent_data[-20:]:
            ts = entry.get('timestamp', '')
            readings.setdefault(ts, {}).update(entry)

        if not readings:
            return 0.0

        current = list(readings.values())[-1]

        sound_moisture_prob = 1.0 if (
            current.get('sound', 'No') == 'Yes' and
            current.get('moisture', 'Dry') == 'Wet'
        ) else 0.0

        pressure_drop_prob = 0.0
        if len(recent_data) > 1:
            try:
                curr_p = float(current.get('pressure', 0))
                prev_p = float(recent_data[-2].get('pressure', 0))
                if curr_p < prev_p:
                    drop = prev_p - curr_p
                    pressure_drop_prob = min(drop / 5.0, 1.0)
            except (ValueError, TypeError):
                pass

        flow_sound_prob = 0.0
        try:
            flow = float(current.get('flow', 0))
            if flow > 0 and current.get('sound', 'No') == 'Yes':
                flow_sound_prob = min(flow / 2.0, 1.0)
        except (ValueError, TypeError):
            pass

        eps = 1e-12
        if (sound_moisture_prob <= eps) and (pressure_drop_prob <= eps) and (flow_sound_prob <= eps):
            final_prob = 0.0
        else:
            raw_prob = (
                self.weights['sound_moisture'] * sound_moisture_prob +
                self.weights['pressure_drop'] * pressure_drop_prob +
                self.weights['flow_sound'] * flow_sound_prob
            )

            smoothed_prob = self._smooth(self.prediction_history['probabilities'] + [raw_prob])
            final_prob = float(smoothed_prob)

        ts_str = datetime.now().strftime('%H:%M:%S')
        self.prediction_history['timestamps'].append(ts_str)
        self.prediction_history['probabilities'].append(final_prob)
        if len(self.prediction_history['timestamps']) > 50:
            self.prediction_history['timestamps'] = self.prediction_history['timestamps'][-50:]
            self.prediction_history['probabilities'] = self.prediction_history['probabilities'][-50:]

        return final_prob

    def add_confirmed_example(self, features, label):
        self.confirmed_data.append({'features': features, 'label': label})

    def train(self, historical_data):
        current_time = time.time()
        if current_time - self.last_training_time < self.training_interval:
            return

        readings = {}
        for entry in historical_data:
            ts = entry.get('timestamp', '')
            readings.setdefault(ts, {}).update(entry)

        complete_readings = [
            r for r in readings.values()
            if all(k in r for k in ['temperature', 'pressure', 'flow', 'sound', 'moisture'])
        ]
        if not complete_readings:
            return

        try:
            self.baseline_temp = sum(float(r['temperature']) for r in complete_readings) / len(complete_readings)
            self.baseline_pressure = sum(float(r['pressure']) for r in complete_readings) / len(complete_readings)
        except (ValueError, TypeError):
            pass

        if self.confirmed_data:
            pos = [ex for ex in self.confirmed_data if ex['label'] == 1]
            if pos:
                sound_moisture_count = sum(
                    1 for ex in pos if ex['features'].get('sound') == 'Yes' and ex['features'].get('moisture') == 'Wet'
                )
                pressure_drop_count = sum(
                    1 for ex in pos if float(ex['features'].get('pressure', 0)) < (self.baseline_pressure or 0)
                )
                flow_sound_count = sum(
                    1 for ex in pos if float(ex['features'].get('flow', 0)) > 0 and ex['features'].get('sound') == 'Yes'
                )

                total = sound_moisture_count + pressure_drop_count + flow_sound_count
                if total > 0:
                    self.weights['sound_moisture'] = max(0.4 * (sound_moisture_count / total), self.min_weights['sound_moisture'])
                    self.weights['pressure_drop'] = max(0.35 * (pressure_drop_count / total), self.min_weights['pressure_drop'])
                    self.weights['flow_sound'] = max(0.25 * (flow_sound_count / total), self.min_weights['flow_sound'])
        else:
            sound_moisture_count = sum(1 for r in complete_readings if r['sound'] == 'Yes' and r['moisture'] == 'Wet')
            pressure_drops = sum(
                1 for i in range(1, len(complete_readings))
                if float(complete_readings[i]['pressure']) < float(complete_readings[i-1]['pressure'])
            )
            flow_sound_count = sum(1 for r in complete_readings if float(r['flow']) > 0 and r['sound'] == 'Yes')

            total_incidents = sound_moisture_count + pressure_drops + flow_sound_count
            if total_incidents > 0:
                self.weights['sound_moisture'] = max(0.4 * (sound_moisture_count / total_incidents), self.min_weights['sound_moisture'])
                self.weights['pressure_drop'] = max(0.35 * (pressure_drops / total_incidents), self.min_weights['pressure_drop'])
                self.weights['flow_sound'] = max(0.25 * (flow_sound_count / total_incidents), self.min_weights['flow_sound'])

        total_w = sum(self.weights.values())
        if total_w > 0:
            self.weights = {k: float(v) / float(total_w) for k, v in self.weights.items()}

        self.last_training_time = current_time

    def load_model(self):
        print("Detection weights:")
        for k, v in self.weights.items():
            print(f"  {k}: {v:.3f}")
        return True