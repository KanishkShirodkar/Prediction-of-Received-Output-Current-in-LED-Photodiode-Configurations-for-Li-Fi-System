# -*- coding: utf-8 -*-
"""Method_1

Original file is located at
    https://colab.research.google.com/drive/1GPm_y6339qHC4MbEM7wSEwMBNsu76ITA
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

# Function to find the closest value in a column of a DataFrame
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

# Generalized function for LED modules
def get_led_module_params(angle_irradiance, led_module_name):
    led_data = {
        'C503D-WAN': {'wavelength': 450, 'luminous_intensity_max': 48000e-3, 'file': 'WhiteLEDLuminousVsAngle.xlsx'},       #White-1
        'C503B-RAN-CA0B0AA1': {'wavelength': 624, 'luminous_intensity_max': 23500e-3, 'file': 'RedLEDLuminousVsAngle.xlsx'},    #Red-2
        'TLHG5420': {'wavelength': 570, 'luminous_intensity_max': 20e-3, 'file': 'GreenLEDLuminousVsWavelength.xlsx'},     #green-3
        'HLMP-CB1A-XY0DD': {'wavelength': 470, 'luminous_intensity_max': 12000e-3, 'file': 'BlueLEDLuminousVsAngle.xlsx'},    #Blue-4
        'SIR-563ST3F': {'wavelength': 940, 'luminous_intensity_max': 11e-3, 'file': 'IRLEDRadianceVsAngle.xlsx', 'is_radiant_flux': True}     #IR-5
    }

    data = led_data.get(led_module_name)
    df = pd.read_excel(f"/content/{data['file']}")
    df['difference'] = abs(df['x'] - angle_irradiance)
    closest_index = df['difference'].idxmin()
    percentage = df.loc[closest_index, 'y']
    luminous_intensity = percentage * data['luminous_intensity_max']
    return data['wavelength'], 15, luminous_intensity  # Assuming half angle is always 15 degrees

# Generalized function for photodiode parameters
def get_photodiode_params(photodiode_module_name):
    photodiode_data = {
        'SFH203': {'responsivity_real': 0.62, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2},
        'MTAPD-06-013/014/015/016': {'responsivity_real': 55, 'active_area': 2e-6, 'field_angle': 20, 'refractive_index': 1.3},
        'APS5130PD7C-P22': {'responsivity_real': 1, 'active_area': 0.85e-6, 'field_angle': 120, 'refractive_index': 1.3},
        'WP7113PD1BT/BD-P22': {'responsivity_real': 0.5, 'active_area': 1e-6, 'field_angle': 20, 'refractive_index': 1.2}     #4
    }
    return photodiode_data.get(photodiode_module_name)

# Function to calculate the photodiode current
def calculate_photodiode_current(photodiode_active_area, distance, angle_of_incidence, angle_irradiance, responsivity, wavelength, photodiode_field_angle, refractive_index, half_angle_of_led, luminous_intensity, led_module_name):
    if led_module_name != 'SIR-563ST3F':
        photopic_luminous_efficacy, photopic_conversion = extract_values(wavelength)
        luminous_flux = (4 * math.pi * (1 - math.cos(math.radians(half_angle_of_led))) / 2) * luminous_intensity
        radiant_flux = luminous_flux / (photopic_luminous_efficacy * photopic_conversion)
    else:
        radiant_flux = luminous_intensity

    transmitted_power = radiant_flux
    optical_filter_gain = 0.9  # Assuming value
    angle_incidence_radians = math.radians(angle_of_incidence)
    photodiode_field_angle_radians = math.radians(photodiode_field_angle)
    angle_irradiance_radians = math.radians(angle_irradiance)
    optical_Concentrator_gain = calculate_Gt(refractive_index, photodiode_field_angle_radians)
    lambertian_order = (-math.log(2)) / (math.log(math.cos(angle_irradiance_radians)))
    omega = 2 * math.pi * (1 - math.cos(half_angle_of_led))
    if angle_incidence_radians <= photodiode_field_angle_radians:
        if led_module_name == 'C503D-WAN':
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_Concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2 *70)
        if led_module_name == 'HLMP-CB1A-XY0DD':
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_Concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2 *10)
        else:
            channel_gain = ( photodiode_active_area * optical_filter_gain * optical_Concentrator_gain * math.cos(angle_incidence_radians)) / (2 * math.pi * (distance/100) ** 2)
    else:
        channel_gain = 0

    current = channel_gain * transmitted_power * responsivity
    return current


def OutputCurrent(distance, angle_of_incidence, angle_irradiance, led_module_name, photodiode_module_name):
    # Get LED module parameters
    wavelength, half_angle_of_led, luminous_intensity = get_led_module_params(angle_irradiance, led_module_name)

    # Get photodiode parameters
    photodiode_params = get_photodiode_params(photodiode_module_name)

    # Calculate responsivity
    responsivity = calculate_responsivity(wavelength, photodiode_params['responsivity_real'], photodiode_module_name, led_module_name)

    # Calculate the photodiode current
    output_current = calculate_photodiode_current(
        photodiode_params['active_area'], distance, angle_of_incidence, angle_irradiance, responsivity, wavelength,
        photodiode_params['field_angle'], photodiode_params['refractive_index'], half_angle_of_led, luminous_intensity, led_module_name
    )

    return output_current


# #current = OutputCurrent(D, AI, AIR, LED, PD)
# #C503D-WAN, C503B-RAN-CA0B0AA1, TLHG5420, HLMP-CB1A-XY0DD, SIR-563ST3F
# #SFH203, MTAPD-06-013/014/015/016, APS5130PD7C-P22, WP7113PD1BT/BD-P22
# current = OutputCurrent(5, 5, 5, 'C503B-RAN-CA0B0AA1', 'WP7113PD1BT/BD-P22')
# print(f"Output Current: {current} A")


# # Define the function to iterate over the specified parameters and store results
# def run_simulation():
#     ## Define the constant and varying parameters
#     AI = 0.1  # Constant angle of incidence
#     AIR_values = [0.1, 5, 10, 15, 20]  # Varying angle of irradiance
#     D_values = [0.000001, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]  # Varying distances
#     LED_values = ['C503B-RAN-CA0B0AA1']#['C503D-WAN', 'C503B-RAN-CA0B0AA1', 'TLHG5420', 'HLMP-CB1A-XY0DD', 'SIR-563ST3F']  # LED combinations
#     PD_values = ['SFH203']#, 'MTAPD-06-013/014/015/016', 'APS5130PD7C-P22', 'WP7113PD1BT/BD-P22']  # PD combinations

#     # Create a list to hold the results
#     results = []

#     # Iterate over all LED and PD combinations
#     for LED in LED_values:
#         for PD in PD_values:
#             if PD == 'APS5130PD7C-P22' and LED not in ['C503B-RAN-CA0B0AA1', 'TLHG5420', 'HLMP-CB1A-XY0DD']:
#                 continue
#             # Iterate over AIR and D combinations for the current LED and PD combination
#             for AIR in AIR_values:
#                 for D in D_values:
#                     # Calculate the output current for the given combination
#                     current = OutputCurrent(D, AI, AIR, LED, PD)    #do not change this function parameter, chnage the variable from AIR to AI vv.

#                     # Store the result in a dictionary
#                     results.append({
#                         'LED': LED,
#                         'PD': PD,
#                         'AIR': AIR,
#                         'D': D,
#                         'Output Current (A)': current
#                     })

#             # Print progress to track the current LED and PD being processed
#             print(f"Processed all combinations for LED: {LED} and PD: {PD}")

#     # Convert the results into a pandas DataFrame
#     df = pd.DataFrame(results)

#     # Write the DataFrame to an Excel file
#     output_file = 'Method_1_output_current_results.xlsx'
#     df.to_excel(output_file, index=False)

#     print(f"Results saved to {output_file}")

# # Run the simulation
# run_simulation()