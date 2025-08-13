import requests
import pandas as pd

class SoilData:
    def __init__(self, latitude: float, longitude: float):
        """
        latitude: + for North, - for South
        longitude: + for East, - for West
        """
        self.latitude = latitude
        self.longitude = longitude
        self.username = "ndungupatrick543@gmail.com"
        self.password = "1234567"
        self.base_url = "https://api.isda-africa.com"
        self.access_token = None
        self.soil_data = None

    def authenticate(self):
        payload = {"username": self.username, "password": self.password}
        headers = {"accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"}
        response = requests.post(f"{self.base_url}/login", data=payload, headers=headers)
        response.raise_for_status()
        self.access_token = response.json().get("access_token")
        if not self.access_token:
            raise ValueError("Failed to get access token")

    def fetch_soil_data(self, depth: str = "0-20"):
        if not self.access_token:
            self.authenticate()
        soil_url = f"{self.base_url}/isdasoil/v2/soilproperty"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {"lat": self.latitude, "lon": self.longitude, "depth": depth}
        response = requests.get(soil_url, headers=headers, params=params)
        response.raise_for_status()
        self.soil_data = response.json()

    def get_dataset(self):
        """Return soil data as a pandas DataFrame"""
        if self.soil_data is None:
            self.fetch_soil_data()

        rows = []
        for prop_name, measurements in self.soil_data.get("property", {}).items():
            for measurement in measurements:
                actual_value = measurement["value"]["value"]
                unit = measurement["value"]["unit"]
                uncertainty_list = measurement.get("uncertainty") or []
                ci_90 = next(
                    (ci for ci in uncertainty_list if ci.get("confidence_interval") == "90%"),
                    {}
                )
                lower = ci_90.get("lower_bound")
                upper = ci_90.get("upper_bound")
                
                rows.append({
                    "Property": prop_name,
                    "Value": actual_value,
                    "Unit": unit,
                    "90% CI Lower": lower,
                    "90% CI Upper": upper
                })
        
        df = pd.DataFrame(rows)
        return df

    def save_to_csv(self, filename="soil_data.csv"):
        """Save the soil dataset as a CSV"""
        df = self.get_dataset()
        df.to_csv(filename, index=False)
        print(f"Dataset saved to {filename}")


# Usage
if __name__ == "__main__":
    soil = SoilData(latitude=-0.7196, longitude=35.2400)
    df = soil.get_dataset()
    print(df)  # prints the dataset
    soil.save_to_csv("my_soil_data.csv")  # saves as CSV
