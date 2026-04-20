# -*- coding: utf-8 -*-
"""Method_3


Original file is located at
    https://colab.research.google.com/drive/1dnwVq8twegvSOabOCF1hZEzKI4zSlc4F
"""

import pandas as pd
import math
import openpyxl

# Function to load the appropriate Excel file
def load_excel_file(photodiode_module_name, led_module_name=None):
    if photodiode_module_name == 'SFH203':
        return pd.read_excel('/content/SFH_203.xlsx')
    elif photodiode_module_name == 'MTAPD-06-013/014/015/016':
        return pd.read_excel('/content/MTAPD-06-013-014-015-016.xlsx')
    elif photodiode_module_name == 'WP7113PD1BT/BD-P22':
        return pd.read_excel('/content/WP7113PD1BT-BD-P22.xlsx')
    elif photodiode_module_name == 'APS5130PD7C-P22':
        if led_module_name == 'C503B-RAN-CA0B0AA1':          #Red-2
            return pd.read_excel('/content/APS5130PD7C-P22_RED.xlsx')
        elif led_module_name == 'TLHG5420':          #green-3
            return pd.read_excel('/content/APS5130PD7C-P22_GREEN.xlsx')
        elif led_module_name == 'HLMP-CB1A-XY0DD':      #Blue-4
            return pd.read_excel('/content/APS5130PD7C-P22_BLUE.xlsx')
        else:
            raise ValueError("Invalid LED module name. For APS5130PD7C-P22, tested only for RED, BLUE, and GREEN LEDs.")
    else:
        raise ValueError("Invalid photodiode module name")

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

# Function to find the closest value
def find_closest_value(df, input_value, column_name):
    df['difference'] = abs(df[column_name] - input_value)
    closest_row = df.loc[df['difference'].idxmin()]
    return closest_row[column_name]

# Function to get photopic luminous efficacy and conversion values based on wavelength
def extract_values(input_wavelength):
    df = pd.read_excel("/content/photometric_to_Radiometric.xlsx")
    closest_wavelength = find_closest_value(df, input_wavelength, 'Wavelength')
    photopic_luminous_efficacy = df[df['Wavelength'] == closest_wavelength]['Photopic_Luminous_Efficacy'].values[0]
    photopic_conversion = df[df['Wavelength'] == closest_wavelength]['Photopic_Conversion'].values[0]
    return photopic_luminous_efficacy, photopic_conversion

# function for LED modules parameters
def get_led_module_params(angle_irradiance, led_module_name):
    led_data = {
        'C503D-WAN': {'wavelength': 450, 'power': 0.0938, 'luminous_intensity_max': 48000e-3},
        'C503B-RAN-CA0B0AA1': {'wavelength': 624, 'power': 0.138, 'luminous_intensity_max': 23500e-3},
        'TLHG5420': {'wavelength': 570, 'power': 0.067, 'luminous_intensity_max': 20e-3},
        'HLMP-CB1A-XY0DD': {'wavelength': 470, 'power': 0.065, 'luminous_intensity_max': 12000e-3},
        'SIR-563ST3F': {'wavelength': 940, 'power': 0.142, 'luminous_intensity_max': 11e-3,'is_radiant_flux': True}
    }
    data = led_data.get(led_module_name)

    return data['wavelength'], data['power'], 15                  # Assuming half angle is always 15

# function for photodiode modules parameters
def get_photodiode_params(photodiode_module_name):
    photodiode_data = {
        'SFH203': {'responsivity_real': 0.62, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2},
        'MTAPD-06-013/014/015/016': {'responsivity_real': 55, 'active_area': 2e-6, 'field_angle': 20, 'refractive_index': 1.3},
        'APS5130PD7C-P22': {'responsivity_real': 1, 'active_area': 0.85e-6, 'field_angle': 120, 'refractive_index': 1.3},
        'WP7113PD1BT/BD-P22': {'responsivity_real': 0.5, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2}     #4
    }
    return photodiode_data.get(photodiode_module_name)

# Function to calculate the photodiode current
def calculate_photodiode_current(photodiode_active_area, distance, angle_of_incidence, angle_irradiance, responsivity, wavelength, photodiode_field_angle, refractive_index, half_angle_of_led, led_module_name, power):
    radiant_flux = power
    transmitted_power = radiant_flux
    optical_filter_gain = 0.9                                 # assuming as 0.9 as this value is not provided in datasheet
    angle_incidence_radians = math.radians(angle_of_incidence)
    photodiode_field_angle_radians = math.radians(photodiode_field_angle)
    angle_irradiance_radians = math.radians(angle_irradiance)
    lambertian_order = (-math.log(2)) / (math.log(math.cos(angle_irradiance_radians)))
    omega = 2 * math.pi * (1 - math.cos(half_angle_of_led))
    optical_Concentrator_gain = calculate_Gt(refractive_index, photodiode_field_angle_radians)
    if angle_incidence_radians <= photodiode_field_angle_radians:
        channel_gain = ((lambertian_order + 1) * photodiode_active_area * math.cos(angle_irradiance_radians) ** lambertian_order * optical_filter_gain * optical_Concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2)
    else:
        channel_gain = 0
    current = channel_gain * transmitted_power * responsivity
    current2 = ((channel_gain * 2 * math.pi) / omega) * transmitted_power * responsivity

    return current

def OutputCurrent(distance, angle_of_incidence, angle_irradiance, led_module_name, photodiode_module_name):
    # Get LED module parameters
    wavelength, power, half_angle_of_led = get_led_module_params(angle_irradiance, led_module_name)
    # Get photodiode parameters
    photodiode_params = get_photodiode_params(photodiode_module_name)
    # Calculate responsivity
    responsivity = calculate_responsivity(wavelength, photodiode_params['responsivity_real'], photodiode_module_name, led_module_name)
    # Calculate the photodiode current
    output_current = calculate_photodiode_current(
        photodiode_params['active_area'], distance, angle_of_incidence, angle_irradiance, responsivity, wavelength,
        photodiode_params['field_angle'], photodiode_params['refractive_index'], half_angle_of_led, led_module_name, power
    )

    return output_current

# #current = OutputCurrent(D, AI, AIR, LED, PD)
# #C503D-WAN, C503B-RAN-CA0B0AA1, TLHG5420, HLMP-CB1A-XY0DD, SIR-563ST3F
# #SFH203, MTAPD-06-013/014/015/016, APS5130PD7C-P22, WP7113PD1BT/BD-P22
# #current = OutputCurrent(5, 5, 5, 'C503B-RAN-CA0B0AA1', 'APS5130PD7C-P22')
# #print(f"Output Current: {current} A")

# # Define the function to iterate over the specified parameters and store results
# def run_simulation():
#     # Define the constant and varying parameters
#     AIR = 0.1  # Constant angle of incidence
#     AI_values = [0.1, 5, 10, 15, 20]  # Varying angle of irradiance
#     D_values = [0.000001, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]  # Varying distances
#     LED_values = ['C503B-RAN-CA0B0AA1']#['C503D-WAN', 'C503B-RAN-CA0B0AA1', 'TLHG5420', 'HLMP-CB1A-XY0DD', 'SIR-563ST3F']  # LED combinations
#     PD_values = ['SFH203']#['SFH203', 'MTAPD-06-013/014/015/016', 'APS5130PD7C-P22', 'WP7113PD1BT/BD-P22']  # PD combinations

#     # Create a list to hold the results
#     results = []

#     # Iterate over all LED and PD combinations
#     for LED in LED_values:
#         for PD in PD_values:
#             if PD == 'APS5130PD7C-P22' and LED not in ['C503B-RAN-CA0B0AA1', 'TLHG5420', 'HLMP-CB1A-XY0DD']:
#                 # Skip the incompatible LED-photodiode pair
#                 print(f"Skipping incompatible combination: LED: {LED} and PD: {PD}")
#                 continue  # Move to the next iteration
#             # Iterate over AI and D combinations for the current LED and PD combination
#             for AI in AI_values:
#                 for D in D_values:
#                     # Calculate the output current for the given combination
#                     current = OutputCurrent(D, AI, AIR, LED, PD)

#                     # Store the result in a dictionary
#                     results.append({
#                         'LED': LED,
#                         'PD': PD,
#                         'AI': AI,
#                         'D': D,
#                         'Output Current (A)': current
#                     })

#             # Print progress to track the current LED and PD being processed
#             print(f"Processed all combinations for LED: {LED} and PD: {PD}")

#     # Convert the results into a pandas DataFrame
#     df = pd.DataFrame(results)

#     # Write the DataFrame to an Excel file
#     output_file = 'Method_3_output_current_results.xlsx'
#     df.to_excel(output_file, index=False)

#     print(f"Results saved to {output_file}")

# # Run the simulation
# run_simulation()