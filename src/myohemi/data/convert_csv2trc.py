"""
Raw MHH mocap CSV -> TRC with virtual joint centres.

Usage:
    python src/myohemi/data/convert_csv2trc.py INPUT.csv <group>/trc/TRIAL.trc

Low-pass filters every marker (4th-order Butterworth, 2 Hz, after linear gap
filling), then writes V_Shoulder / V_Elbow / V_Wrist / V_Vector / V_Sternum plus
the raw CS_1-CS_4 chest-plate markers.
"""
import pandas as pd
from scipy.signal import butter, filtfilt
import os
import sys

DATA_RATE = 200.0

def process_kinematic_data(filepath):
    """
    Loads and processes the MHH kinematic data from a CSV file into a
    structured DataFrame with a multi-level header.
    """
    try:
        header_df = pd.read_csv(filepath, header=None, nrows=2, sep=',')
        marker_names = header_df.iloc[0].str.strip().ffill()
        axis_names = header_df.iloc[1].str.strip()
        multi_index = pd.MultiIndex.from_arrays([marker_names, axis_names])
        data = pd.read_csv(filepath, header=None, skiprows=2, names=multi_index, sep=',')
        return data
    except FileNotFoundError:
        print(f"Error: The file was not found at {filepath}")
        return None
    except Exception as e:
        print(f"An error occurred while processing the file: {e}")
        return None

def filter_data(df, cutoff=2, fs=200, order=4):
    """
    Applies a low-pass Butterworth filter to all marker data. Assumes a 200Hz
    sampling rate for the kinematic data.
    """
    nyquist = 0.5 * fs
    normal_cutoff = cutoff / nyquist
    b, a = butter(order, normal_cutoff, btype='low', analog=False)
    
    filtered_df = df.copy()
    for col in df.columns:
        # Interpolate to fill any NaNs before filtering
        series = filtered_df[col].interpolate(method='linear', limit_direction='both')
        filtered_df[col] = filtfilt(b, a, series)
        
    return filtered_df

def calculate_virtual_joints(df):
    """
    Calculates the virtual joint centers (Shoulder, Elbow, Wrist) and a
    V_Vector marker for wrist rotation from the anatomical markers.
    """
    processed_df = df.copy()

    # Virtual Wrist Center: Midpoint between WRA (thumb-side) and WRB (pinky-side)
    processed_df[('V_Wrist', 'X')] = (processed_df['WRA']['X'] + processed_df['WRB']['X']) / 2
    processed_df[('V_Wrist', 'Y')] = (processed_df['WRA']['Y'] + processed_df['WRB']['Y']) / 2
    processed_df[('V_Wrist', 'Z')] = (processed_df['WRA']['Z'] + processed_df['WRB']['Z']) / 2

    # Virtual Elbow Center: Midpoint between ELB_L (lateral) and ELB_M (medial)
    processed_df[('V_Elbow', 'X')] = (processed_df['ELB_L']['X'] + processed_df['ELB_M']['X']) / 2
    processed_df[('V_Elbow', 'Y')] = (processed_df['ELB_L']['Y'] + processed_df['ELB_M']['Y']) / 2
    processed_df[('V_Elbow', 'Z')] = (processed_df['ELB_L']['Z'] + processed_df['ELB_M']['Z']) / 2

    # Virtual Shoulder Center: Centroid of the three acromial markers
    processed_df[('V_Shoulder', 'X')] = (processed_df['SA_1']['X'] + processed_df['SA_2']['X'] + processed_df['SA_3']['X']) / 3
    processed_df[('V_Shoulder', 'Y')] = (processed_df['SA_1']['Y'] + processed_df['SA_2']['Y'] + processed_df['SA_3']['Y']) / 3
    processed_df[('V_Shoulder', 'Z')] = (processed_df['SA_1']['Z'] + processed_df['SA_2']['Z'] + processed_df['SA_3']['Z']) / 3

    # V_Vector: Wrist center + 0.5 * (WRB - WRA), gives wrist rotation reference
    processed_df[('V_Vector', 'X')] = processed_df[('V_Wrist', 'X')] + 0.5 * (processed_df['WRB']['X'] - processed_df['WRA']['X'])
    processed_df[('V_Vector', 'Y')] = processed_df[('V_Wrist', 'Y')] + 0.5 * (processed_df['WRB']['Y'] - processed_df['WRA']['Y'])
    processed_df[('V_Vector', 'Z')] = processed_df[('V_Wrist', 'Z')] + 0.5 * (processed_df['WRB']['Z'] - processed_df['WRA']['Z'])

    # V_Sternum: Centroid of the four thorax cluster markers (CS_1–CS_4)
    for ax in ['X', 'Y', 'Z']:
        processed_df[('V_Sternum', ax)] = (
            processed_df['CS_1'][ax] + processed_df['CS_2'][ax] +
            processed_df['CS_3'][ax] + processed_df['CS_4'][ax]
        ) / 4.0

    return processed_df

def save_to_trc(df, trc_filepath, data_rate=200):
    """
    Saves the processed DataFrame to a .trc (Track Row Column) file format
    that is compatible with MyoSuite and OpenSim.
    """
    markers_to_save = ['V_Shoulder', 'V_Elbow', 'V_Wrist', 'V_Vector', 'V_Sternum',
                       'CS_1', 'CS_2', 'CS_3', 'CS_4']
    
    trc_df = df[markers_to_save]
    
    num_markers = len(markers_to_save)
    num_frames = len(trc_df)
    
    data_out = pd.DataFrame()
    data_out['Frame#'] = range(1, num_frames + 1)
    data_out['Time'] = trc_df.index / data_rate
    
    for marker in markers_to_save:
        for coord in ['X', 'Y', 'Z']:
            data_out[f'{marker}_{coord}'] = trc_df[(marker, coord)].values

    # Write the TRC file header
    with open(trc_filepath, 'w') as f:
        f.write(f"PathFileType\t4\t(X/Y/Z)\t{trc_filepath}\n")
        f.write("DataRate\tCameraRate\tNumFrames\tNumMarkers\tUnits\tOrigDataRate\tOrigDataStartFrame\tOrigNumFrames\n")
        f.write(f"{data_rate}\t{data_rate}\t{num_frames}\t{num_markers}\tmm\t{data_rate}\t1\t{num_frames}\n")
        f.write("Frame#\tTime\t" + "\t".join([f"{marker}\t\t" for marker in markers_to_save]) + "\n")
        f.write("\t\t" + "\t".join([f"X{i+1}\tY{i+1}\tZ{i+1}" for i in range(num_markers)]) + "\n")
        f.write("\n")

    data_out.to_csv(trc_filepath, sep='\t', index=False, header=False, mode='a', lineterminator='\n')
    print(f"✓ Successfully saved refined data to: {trc_filepath}")

# --- Main Execution Block ---
def convert(csv_path, trc_path, data_rate=DATA_RATE):
    """Raw CSV -> filtered virtual-joint TRC. Raises if the CSV cannot be read."""
    raw = process_kinematic_data(csv_path)
    if raw is None:
        raise RuntimeError(f"could not read {csv_path}")
    # A marker with no data at all cannot be gap-filled, and every virtual joint
    # built from it would be NaN (e.g. healthy 15_12_1 has no ELB_M).
    required = ["WRA", "WRB", "ELB_L", "ELB_M", "SA_1", "SA_2", "SA_3",
                "CS_1", "CS_2", "CS_3", "CS_4"]
    empty = [m for m in required if m not in raw or raw[m].isna().all().all()]
    if empty:
        raise ValueError(f"{os.path.basename(csv_path)}: no data for marker(s) {', '.join(empty)}")
    out_dir = os.path.dirname(trc_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    save_to_trc(calculate_virtual_joints(filter_data(raw)), trc_path, data_rate=data_rate)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    convert(sys.argv[1], sys.argv[2])
