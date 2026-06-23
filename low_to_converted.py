
import pandas as pd

# --- Load your CSV file ---
file_path = r"c:\Users\hritik.sachan\Downloads\19.Converted FIlght\Converted file with frequncy comaprision\Low FIle For Scheduele(June Old) rest new.csv"
df = pd.read_csv(file_path, skiprows=1)


# -------- A/C TYPE MAPPING --------
ac_type_map = {
    "320": "320", "321": "321", "323": "321",
    "32P": "320", "32S": "320", "32C": "320",
    "32D": "320", "32M": "320", "32G": "320",
    "32R": "320", "32Y": "320", "32H": "320",
    "32V": "321", "32T": "321", "32Z": "321",
    "ATR": "ATR", "AT7": "ATR",
    "777": "777", "77Q": "777", "77B": "777",
    "78A": "787", "77W": "777",
    "737": "320", "73B": "320", "7M8": "320"
}




station_map = {
    "AGR": ("North", "Tier II", "D"),
    "AGX": ("South I", "Tier II", "D"),
    "AIP": ("North", "Tier II", "D"),
    "AJL": ("East", "Tier II", "D"),
    "ALA": ("Intl", "Intl", "I"),
    "AMD": ("West", "Tier I", "D"),
    "AMS": ("Intl", "Intl", "I"),
    "ATH": ("Intl", "Intl", "I"),
    "ATQ": ("North", "Tier II", "D"),
    "AUH": ("Intl", "Intl", "I"),
    "AYJ": ("North", "Tier II", "D"),
    "BAH": ("Intl", "Intl", "I"),
    "BBI": ("South II", "Tier I", "D"),
    "BCN": ("Intl", "Intl", "I"),
    "BDQ": ("West", "Tier II", "D"),
    "BEK": ("North", "Tier II", "D"),
    "BHJ": ("West", "Tier II", "D"),
    "BHO": ("West", "Tier II", "D"),
    "BHU": ("West", "Tier II", "D"),
    "BKB": ("North", "Tier II", "D"),
    "BKK": ("Intl", "Intl", "I"),
    "BLR": ("South I", "Metro", "D"),
    "BLR-T1": ("South I", "Metro", "D"),
    "BLR-T2": ("South I", "Metro", "D"),
    "BOM-T1": ("West", "Metro", "D"),
    "BOM-T2": ("West", "Metro", "D"),
    "DEL-T1": ("North", "Metro", "D"),
    "DEL-T2": ("North", "Metro", "D"),
    "DEL-T3": ("North", "Metro", "D"),
    "BOM": ("West", "Metro", "D"),
    "CAN": ("Intl", "Intl", "I"),
    "CCJ": ("South I", "Tier II", "D"),
    "CCU": ("East", "Metro", "D"),
    "CDP": ("South II", "Tier II", "D"),
    "CGK": ("Intl", "Intl", "I"),
    "CJB": ("South I", "Tier I", "D"),
    "CMB": ("Intl", "Intl", "I"),
    "CNN": ("South I", "Tier II", "D"),
    "COK": ("South I", "Tier I", "D"),
    "CPH": ("Intl", "Intl", "I"),
    "DAC": ("Intl", "Intl", "I"),
    "DBR": ("East", "Tier II", "D"),
    "DED": ("North", "Tier II", "D"),
    "DEL": ("North", "Metro", "D"),
    "DGH": ("East", "Tier II", "D"),
    "DHM": ("North", "Tier II", "D"),
    "DIB": ("East", "Tier II", "D"),
    "DIU": ("West", "Tier II", "D"),
    "DMM": ("Intl", "Intl", "I"),
    "DMU": ("East", "Tier II", "D"),
    "DOH": ("Intl", "Intl", "I"),
    "DPS": ("Intl", "Intl", "I"),
    "DXB": ("Intl", "Intl", "I"),
    "DXN": ("North", "Metro", "D"),
    "DYU": ("Intl", "Intl", "I"),
    "EVN": ("Intl", "Intl", "I"),
    "FJR": ("Intl", "Intl", "I"),
    "FRU": ("Intl", "Intl", "I"),
    "GAU": ("East", "Tier I", "D"),
    "GAY": ("East", "Tier II", "D"),
    "GDB": ("West", "Tier II", "D"),
    "GOI": ("West", "Tier I", "D"),
    "GOP": ("North", "Tier II", "D"),
    "GOX": ("West", "Tier I", "D"),
    "GWL": ("West", "Tier II", "D"),
    "GYD": ("Intl", "Intl", "I"),
    "HAN": ("Intl", "Intl", "I"),
    "HBX": ("South I", "Tier II", "D"),
    "HDO": ("North", "Metro", "D"),
    "HGI": ("East", "Tier II", "D"),
    "HJR": ("West", "Tier II", "D"),
    "HKG": ("Intl", "Intl", "I"),
    "HKT": ("Intl", "Intl", "I"),
    "HSR": ("West", "Tier II", "D"),
    "HYD": ("South II", "Metro", "D"),
    "ICN": ("Intl", "Intl", "I"),
    "IDR": ("West", "Tier I", "D"),
    "IMF": ("East", "Tier II", "D"),
    "ISK": ("West", "Tier II", "D"),
    "IST": ("Intl", "Intl", "I"),
    "IXA": ("East", "Tier II", "D"),
    "IXB": ("East", "Tier II", "D"),
    "IXC": ("North", "Tier I", "D"),
    "IXD": ("North", "Tier II", "D"),
    "IXE": ("South I", "Tier II", "D"),
    "IXG": ("South I", "Tier II", "D"),
    "IXJ": ("North", "Tier II", "D"),
    "IXL": ("North", "Tier II", "D"),
    "IXM": ("South I", "Tier II", "D"),
    "IXR": ("East", "Tier II", "D"),
    "IXS": ("East", "Tier II", "D"),
    "IXU": ("West", "Tier II", "D"),
    "IXZ": ("South I", "Tier II", "D"),
    "JAF": ("Intl", "Intl", "I"),
    "JAI": ("North", "Tier I", "D"),
    "JDH": ("North", "Tier II", "D"),
    "JED": ("Intl", "Intl", "I"),
    "JGA": ("West", "Tier II", "D"),
    "JGB": ("South II", "Tier II", "D"),
    "JLR": ("West", "Tier II", "D"),
    "JRG": ("South II", "Tier II", "D"),
    "JRH": ("East", "Tier II", "D"),
    "JSA": ("North", "Tier II", "D"),
    "KBV": ("Intl", "Intl", "I"),
    "KJB": ("South II", "Tier II", "D"),
    "KLH": ("West", "Tier II", "D"),
    "KNU": ("North", "Tier II", "D"),
    "KQH": ("North", "Tier II", "D"),
    "KTI": ("Intl", "Intl", "I"),
    "KTM": ("Intl", "Intl", "I"),
    "KUL": ("Intl", "Intl", "I"),
    "KWI": ("Intl", "Intl", "I"),
    "LGK": ("Intl", "Intl", "I"),
    "LHR": ("Intl", "Intl", "I"),
    "LKO": ("North", "Tier I", "D"),
    "MAA": ("South I", "Metro", "D"),
    "MAN": ("Intl", "Intl", "I"),
    "MCT": ("Intl", "Intl", "I"),
    "MED": ("Intl", "Intl", "I"),
    "MLE": ("Intl", "Intl", "I"),
    "MRU": ("Intl", "Intl", "I"),
    "MYQ": ("South I", "Tier II", "D"),
    "NAG": ("West", "Tier I", "D"),
    "NBO": ("Intl", "Intl", "I"),
    "NMI": ("West", "Metro", "D"),
    "NQZ": ("Intl", "Intl", "I"),
    "PAT": ("East", "Tier I", "D"),
    "PEN": ("Intl", "Intl", "I"),
    "PGH": ("North", "Tier II", "D"),
    "PNH": ("Intl", "Intl", "I"),
    "PNQ": ("West", "Tier I", "D"),
    "PNY": ("South I", "Tier II", "D"),
    "PVG": ("Intl", "Intl", "I"),
    "PXN": ("East", "Tier II", "D"),
    "RDP": ("East", "Tier II", "D"),
    "REW": ("West", "Tier II", "D"),
    "RJA": ("South II", "Tier II", "D"),
    "RKT": ("Intl", "Intl", "I"),
    "RPR": ("South II", "Tier I", "D"),
    "RQY": ("South I", "Tier II", "D"),
    "RRK": ("South II", "Tier I", "D"),
    "RUH": ("Intl", "Intl", "I"),
    "RUN": ("Intl", "Intl", "I"),
    "SAG": ("West", "Tier II", "D"),
    "SAI": ("Intl", "Intl", "I"),
    "SEZ": ("Intl", "Intl", "I"),
    "SGN": ("Intl", "Intl", "I"),
    "SHJ": ("Intl", "Intl", "I"),
    "SHL": ("East", "Tier II", "D"),
    "SIN": ("Intl", "Intl", "I"),
    "STV": ("West", "Tier II", "D"),
    "SXR": ("North", "Tier II", "D"),
    "SXV": ("South I", "Tier II", "D"),
    "TAS": ("Intl", "Intl", "I"),
    "TBS": ("Intl", "Intl", "I"),
    "TCR": ("South I", "Tier II", "D"),
    "TFU": ("Intl", "Intl", "I"),
    "TIR": ("South II", "Tier II", "D"),
    "TRV": ("South I", "Tier II", "D"),
    "TRZ": ("South I", "Tier II", "D"),
    "UDR": ("North", "Tier II", "D"),
    "VGA": ("South II", "Tier II", "D"),
    "VNS": ("North", "Tier II", "D"),
    "VTZ": ("South II", "Tier II", "D"),
    "XMN": ("Intl", "Intl", "I"),
}


region_map = {k: v[0] for k, v in station_map.items()}
station_type_map = {k: v[1] for k, v in station_map.items()}

# =========================
# DATE CONVERSION
# =========================
date_columns = ['Dept Date', 'Shift Flt Date', 'Arvl Date']
for col in date_columns:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors='coerce')

# =========================
# TIME HELPERS
# =========================
def time_to_minutes(t):
    if pd.isna(t): return 0
    t = int(t)
    return (t // 100) * 60 + (t % 100)

def minutes_to_HHMM(m):
    m = m % (24 * 60)
    return (m // 60) * 100 + (m % 60)

# =========================
# TIME CALCULATIONS
# =========================
df['Dept Time Min'] = df['Dept Time'].apply(time_to_minutes)
df['Arvl Time Min'] = df['Arvl Time'].apply(time_to_minutes)

df['Prev_Arvl_Min'] = df['Arvl Time Min'].shift(1)
df['Prev_Line_Num'] = df['Line Num'].shift(1)
df['Prev_Dept_Date'] = df['Dept Date'].shift(1)

same_flight = (df['Line Num'] == df['Prev_Line_Num']) & (df['Dept Date'] == df['Prev_Dept_Date'])

df['Ground_time'] = df['Dept Time Min'] - df['Prev_Arvl_Min']
df.loc[~same_flight, 'Ground_time'] = 0
df['Ground_time'] = df['Ground_time'].where(df['Ground_time'] >= 0, df['Ground_time'] + 1440)

df['ARR_TIME_FOR_DEP_Sta_Min'] = df['Dept Time Min'] - df['Ground_time']
df['ARR_TIME_FOR_DEP_Sta'] = df['ARR_TIME_FOR_DEP_Sta_Min'].apply(minutes_to_HHMM)

df.loc[df['ARR_TIME_FOR_DEP_Sta'] == df['Dept Time'], 'ARR_TIME_FOR_DEP_Sta'] = 'BASE_FLIGHT'

df['Prev_Dept_Sta'] = df['Dept Sta'].shift(1)
df['Prev_Flt_Num'] = df['Flt Num'].shift(1)
df.loc[~same_flight, ['Prev_Dept_Sta', 'Prev_Flt_Num']] = 'BASE_FLIGHT'

df.drop(['Dept Time Min','Arvl Time Min','ARR_TIME_FOR_DEP_Sta_Min',
         'Prev_Arvl_Min','Prev_Line_Num','Prev_Dept_Date'], axis=1, inplace=True)

# =========================
# FILTERED COPY
# =========================
df_filtered = df.copy()

df_filtered['Month'] = df_filtered['Dept Date'].dt.month
df_filtered['Day'] = df_filtered['Dept Date'].dt.day

month_ranges = {
    4:(20,26),5:(25,31),6:(22,28),7:(20,26),
    8:(24,30),9:(14,20),10:(19,25),11:(23,29),12:(21,27)
}

mask = pd.Series(False, index=df_filtered.index)
for m,(s,e) in month_ranges.items():
    mask |= (df_filtered['Month']==m)&(df_filtered['Day']>=s)&(df_filtered['Day']<=e)

df_filtered = df_filtered[mask]
df_filtered.drop(['Month','Day'], axis=1, inplace=True)

df_filtered['Week Day'] = df_filtered['Dept Date'].dt.strftime('%a')
df_filtered['Week Day Number'] = df_filtered['Dept Date'].dt.weekday + 1

# =========================
# SUMMARY
# =========================
df_summary = df_filtered.copy()
df_summary['Month'] = df_summary['Dept Date'].dt.strftime('%b-%y')

# --- Format Times ---
def format_time(t):
    if pd.isna(t): return ''
    t = int(float(t))
    return f"{t//100:02d}:{t%100:02d}:00"

df_summary['Dept Time'] = df_summary['Dept Time'].apply(format_time)
df_summary['Arvl Time'] = df_summary['Arvl Time'].apply(format_time)

# --- Clean Base ---
df_summary['Prev_Dept_Sta'] = df_summary['Prev_Dept_Sta'].replace('BASE_FLIGHT','Base')
df_summary['ARR_TIME_FOR_DEP_Sta'] = df_summary['ARR_TIME_FOR_DEP_Sta'].replace('BASE_FLIGHT','Base')


group_cols = [
    'Month',
    'Flt Num',
    'Equip',
    'Prev_Dept_Sta',
    'ARR_TIME_FOR_DEP_Sta',
    'Dept Sta',
    'Dept Time',
    'Arvl Sta',
    'Arvl Time'
]

freq_df = (
    df_summary.groupby(group_cols)['Week Day Number']
    .apply(lambda x: ''.join(
        str(d) if d in set(x) else '.'
        for d in range(1, 8)
    ))
    .reset_index(name='Frequency')
)
df_summary = df_summary.merge(freq_df, on=group_cols, how='left')


# =========================
# COUNT DAYS FROM FREQUENCY
# =========================
def count_frequency_days(freq):
    return sum(ch.isdigit() for ch in str(freq))

df_summary['Frequency Count'] = df_summary['Frequency'].apply(count_frequency_days)

# =========================
# CLEAN + ADD NEW COLUMNS
# =========================
for d in [df, df_filtered, df_summary]:

    if 'Equip' in d.columns:
        d['Equip'] = d['Equip'].astype(str).str.strip()
        d['A/C Type'] = d['Equip'].map(ac_type_map).fillna('UNKNOWN')

    if 'Dept Sta' in d.columns:
        d['Dept Sta Clean'] = d['Dept Sta'].astype(str).str.split('-').str[0]
        d['Region'] = d['Dept Sta Clean'].map(region_map).fillna('Unknown')
        d['Station Type'] = d['Dept Sta Clean'].map(station_type_map).fillna('Unknown')

    if 'AC Config' in d.columns:
        d['No.Of Seat'] = (
            d['AC Config']
            .astype(str)
            .str.extract(r'Y(\d+)')
            .astype(float)
            .fillna(0)
            .astype(int)
        )

# =========================
# FORMAT ARR TIME
# =========================
def format_arr_time(t):
    if t == 'Base' or pd.isna(t):
        return t
    t = int(float(t))
    return f"{t//100}:{t%100:02d}"

df_summary['ARR_TIME_FOR_DEP_Sta'] = df_summary['ARR_TIME_FOR_DEP_Sta'].apply(format_arr_time)

# =========================
# REMOVE DUPLICATES
# =========================
df_summary = df_summary.drop_duplicates(subset=[
    'Month','Flt Num','Frequency','Equip',
    'Prev_Dept_Sta','ARR_TIME_FOR_DEP_Sta',
    'Dept Sta','Dept Time','Arvl Sta','Arvl Time'
])

# =========================
# J FLIGHTS
# =========================
df_summary_j = df_summary[df_summary['Service Type'].str.strip().str.upper()=='J'].copy()
df_summary_j['Frequency Count'] = df_summary_j['Frequency'].apply(count_frequency_days)
# =========================
# ADD TERMINAL COLUMNS
# =========================

metro_stations = ['BLR', 'BOM', 'DEL', 'MAA']

for d in [df, df_filtered, df_summary, df_summary_j]:

    # --- Departure Terminal ---
    if 'Dept Sta' in d.columns and 'Dept Tr' in d.columns:
        d['Departure Terminal'] = d['Dept Sta']
        mask_dep = d['Dept Sta'].isin(metro_stations) & d['Dept Tr'].notna()
        d.loc[mask_dep, 'Departure Terminal'] = (
            d.loc[mask_dep, 'Dept Sta'] + '-T' + d.loc[mask_dep, 'Dept Tr'].astype(int).astype(str)
        )

    # --- Arrival Terminal ---
    if 'Arvl Sta' in d.columns and 'Arvl Tr' in d.columns:
        d['Arrival Terminal'] = d['Arvl Sta']
        mask_arr = d['Arvl Sta'].isin(metro_stations) & d['Arvl Tr'].notna()
        d.loc[mask_arr, 'Arrival Terminal'] = (
            d.loc[mask_arr, 'Arvl Sta'] + '-T' + d.loc[mask_arr, 'Arvl Tr'].astype(int).astype(str)
        )


for d in [df_filtered, df_summary, df_summary_j]:
    d['Service Type'] = d['Service Type'].astype(str).str.strip().str.upper()


# =========================
# FINAL SELECT
# =========================
cols = [
    'Month',
    'Flt Num',
    'Frequency',
    'Frequency Count',   # 👈 ADD THIS
    'Service Type',
    'Equip',
    'A/C Type',
    'No.Of Seat',
    'Region',
    'Station Type',
    'Departure Terminal',
    'Arrival Terminal',
    'Prev_Dept_Sta',
    'ARR_TIME_FOR_DEP_Sta',
    'Dept Sta',
    'Dept Time',
    'Arvl Sta',
    'Arvl Time'
]

df_summary = df_summary[cols]
df_summary_j = df_summary_j[cols]




# =========================
# EXPORT
# =========================
output_path = r"c:\Users\hritik.sachan\Downloads\19.Converted FIlght\Converted file with frequncy comaprision\Frerquency File Output.xlsx"

with pd.ExcelWriter(output_path, engine='openpyxl') as writer:

    df.to_excel(
        writer,
        sheet_name='Original Data',
        index=False
    )

    df_filtered.to_excel(
        writer,
        sheet_name='Converted File raw',
        index=False
    )

    df_summary.to_excel(
        writer,
        sheet_name='Summary Output',
        index=False
    )

    df_summary_j.to_excel(
        writer,
        sheet_name='Summary Output_only_J flights',
        index=False
    )


print(f"✅ File saved successfully at: {output_path}")


 