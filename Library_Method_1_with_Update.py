import pandas as pd
import math
import json
import os

# Loading the Modules from JSON if it exists, or else use default values
def load_modules():
    if os.path.exists("led_modules.json"):
        with open("led_modules.json", "r") as f:
            led_data = json.load(f)
    else:
        led_data = {
            'C503D-WAN': {'wavelength': 450, 'luminous_intensity_max': 48000e-3, 'file': 'WhiteLEDLuminousVsAngle.xlsx'},
            'C503B-RAN-CA0B0AA1': {'wavelength': 624, 'luminous_intensity_max': 23500e-3, 'file': 'RedLEDLuminousVsAngle.xlsx'},
            'TLHG5420': {'wavelength': 570, 'luminous_intensity_max': 20e-3, 'file': 'GreenLEDLuminousVsWavelength.xlsx'},
            'HLMP-CB1A-XY0DD': {'wavelength': 470, 'luminous_intensity_max': 12000e-3, 'file': 'BlueLEDLuminousVsAngle.xlsx'},
            'SIR-563ST3F': {'wavelength': 940, 'luminous_intensity_max': 11e-3, 'file': 'IRLEDRadianceVsAngle.xlsx', 'is_radiant_flux': True}
        }

    if os.path.exists("photodiode_modules.json"):
        with open("photodiode_modules.json", "r") as f:
            photodiode_data = json.load(f)
    else:
        photodiode_data = {
            'SFH203': {'responsivity_real': 0.62, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2, 'file': '/content/SFH_203.xlsx'},
            'MTAPD-06-013/014/015/016': {'responsivity_real': 55, 'active_area': 2e-6, 'field_angle': 20, 'refractive_index': 1.3, 'file': '/content/MTAPD-06-013-014-015-016.xlsx'},
            'APS5130PD7C-P22': {'responsivity_real': 1, 'active_area': 0.85e-6, 'field_angle': 120, 'refractive_index': 1.3, 'file': '/content/APS5130PD7C-P22_RED.xlsx'},
            'WP7113PD1BT/BD-P22': {'responsivity_real': 0.5, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2, 'file': '/content/WP7113PD1BT-BD-P22.xlsx'}
        }

    return led_data, photodiode_data


# Save the updated LED or Photodiode modules data in to JSON file
def save_modules(led_data, photodiode_data):
    with open("led_modules.json", "w") as f:
        json.dump(led_data, f, indent=4)
    with open("photodiode_modules.json", "w") as f:
        json.dump(photodiode_data, f, indent=4)


# Function to add or update a LED module
def Update_LED(led_id, wavelength, luminous_intensity_max, file_path, is_radiant_flux=False):
    led_data, photodiode_data = load_modules()
    led_data[led_id] = {
        'wavelength': wavelength,
        'luminous_intensity_max': luminous_intensity_max,
        'file': file_path,
        'is_radiant_flux': is_radiant_flux
    }
    save_modules(led_data, photodiode_data)
    print(f"LED module '{led_id}' updated successfully!")


# Function to add or update a Photodiode module
def Update_Photodiode(pd_id, responsivity_real, active_area, field_angle, refractive_index, file_path):
    led_data, photodiode_data = load_modules()
    photodiode_data[pd_id] = {
        'responsivity_real': responsivity_real,
        'active_area': active_area,
        'field_angle': field_angle,
        'refractive_index': refractive_index,
        'file': file_path
    }
    save_modules(led_data, photodiode_data)
    print(f"Photodiode module '{pd_id}' updated successfully!")


# Function to load the Excel file depending on input by user
def load_excel_file(photodiode_module_name, led_module_name=None):
    led_data, photodiode_data = load_modules()
    if photodiode_module_name in photodiode_data:
        return pd.read_excel(photodiode_data[photodiode_module_name]['file'])
    elif led_module_name in led_data:
        return pd.read_excel(led_data[led_module_name]['file'])
    else:
        raise ValueError("Invalid LED or Photodiode module name.")


# Function to calculate responsivity based on the loaded data
def calculate_responsivity(wavelength, responsivity_real, photodiode_module_name, led_module_name):
    df = load_excel_file(photodiode_module_name, led_module_name)
    df['difference'] = abs(df['x'] - wavelength)
    closest_index = df['difference'].idxmin()
    percentage = df.loc[closest_index, 'y']
    responsivity = percentage * responsivity_real / 100
    return responsivity


# Function to calculate the optical concentrator gain
def calculate_Gt(refractive_index, photodiode_field_angle_radians):
    return refractive_index ** 2 / math.sin(photodiode_field_angle_radians) ** 2
    
def find_closest_value(df, input_value, column_name):
    df['difference'] = abs(df[column_name] - input_value)
    closest_row = df.loc[df['difference'].idxmin()]
    return closest_row[column_name]

# Function to extract photopic luminous efficacy and conversion values based on wavelength
def extract_values(input_wavelength):
    df = pd.read_excel("/content/photometric_to_Radiometric.xlsx")
    closest_wavelength = find_closest_value(df, input_wavelength, 'Wavelength')
    photopic_luminous_efficacy = df[df['Wavelength'] == closest_wavelength]['Photopic_Luminous_Efficacy'].values[0]
    photopic_conversion = df[df['Wavelength'] == closest_wavelength]['Photopic_Conversion'].values[0]
    return photopic_luminous_efficacy, photopic_conversion


# Get LED parameters
def get_led_module_params(angle_irradiance, led_module_name):
    led_data, _ = load_modules()
    data = led_data.get(led_module_name)
    df = pd.read_excel(data['file'])
    df['difference'] = abs(df['x'] - angle_irradiance)
    closest_index = df['difference'].idxmin()
    percentage = df.loc[closest_index, 'y']
    luminous_intensity = percentage * data['luminous_intensity_max']
    return data['wavelength'], 15, luminous_intensity  # Assuming half angle is always 15


# Calculate photodiode current
def calculate_photodiode_current(photodiode_active_area, distance, angle_of_incidence, angle_irradiance, responsivity, wavelength, photodiode_field_angle, refractive_index, half_angle_of_led, luminous_intensity, led_module_name):
    if led_module_name != 'SIR-563ST3F':
        photopic_luminous_efficacy, photopic_conversion = extract_values(wavelength)
        luminous_flux = (4 * math.pi * (1 - math.cos(math.radians(half_angle_of_led))) / 2) * luminous_intensity
        radiant_flux = luminous_flux / (photopic_luminous_efficacy * photopic_conversion)
    else:
        radiant_flux = luminous_intensity

    transmitted_power = radiant_flux
    optical_filter_gain = 0.9
    angle_incidence_radians = math.radians(angle_of_incidence)
    photodiode_field_angle_radians = math.radians(photodiode_field_angle)
    angle_irradiance_radians = math.radians(angle_irradiance)
    lambertian_order = (-math.log(2)) / (math.log(math.cos(angle_irradiance_radians)))
    omega = 2 * math.pi * (1 - math.cos(half_angle_of_led))
    optical_concentrator_gain = calculate_Gt(refractive_index, photodiode_field_angle_radians)

    if angle_incidence_radians <= photodiode_field_angle_radians:
        if led_module_name == 'C503D-WAN':
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2 *70)
        elif led_module_name == 'HLMP-CB1A-XY0DD':
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2 *10)
        else:
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2)
    else:
        channel_gain = 0

    current = channel_gain * transmitted_power * responsivity
    return current


# Function to calculate output current
def OutputCurrent(distance, angle_of_incidence, angle_irradiance, led_module_name, photodiode_module_name):
    led_data, photodiode_data = load_modules()
    led_params = get_led_module_params(angle_irradiance, led_module_name)
    photodiode_params = photodiode_data.get(photodiode_module_name)

    if not led_params or not photodiode_params:
        raise ValueError("Invalid LED or Photodiode module name.")

    wavelength, half_angle_of_led, luminous_intensity = led_params
    responsivity = calculate_responsivity(wavelength, photodiode_params['responsivity_real'], photodiode_module_name, led_module_name)
    output_current = calculate_photodiode_current(
        photodiode_params['active_area'], distance, angle_of_incidence, angle_irradiance, responsivity, wavelength,
        photodiode_params['field_angle'], photodiode_params['refractive_index'], half_angle_of_led, luminous_intensity, led_module_name
    )
    return output_current


#C503D-WAN, C503B-RAN-CA0B0AA1, TLHG5420, HLMP-CB1A-XY0DD, SIR-563ST3F
#SFH203, MTAPD-06-013/014/015/016, APS5130PD7C-P22, WP7113PD1BT/BD-P22

#OutputCurrent(Distance,0.1,Angle incidence,'C503D-WAN','SFH203')
#Update_Photodiode('KanishkPD', 0.8, 1, 20, 1.5, '/content/SFH_203.xlsx')
#Update_LED('KanishkLED', 450, 100, 'RedLEDLuminousVsAngle.xlsx', is_radiant_flux=False)
x=OutputCurrent(5,0.1,10,'C503B-RAN-CA0B0AA1','SFH203')
print(x)