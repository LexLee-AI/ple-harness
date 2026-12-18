import csv
import math

# Read simulation data
data = []
with open('/app/files/Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv', 'r') as f:
    for line in f:
        line = line.strip()
        if line.startswith('#') or not line:
            continue
        # Handle header
        if line.startswith('time_min'):
            continue
        parts = line.split(',')
        data.append([float(x) for x in parts])

print(f"Read {len(data)} data points")
print(f"Time range: {data[0][0]} to {data[-1][0]} minutes")

# ASTM E119 criteria
initial_temp = 21.0
single_point_rise = 181.0  # °C rise
average_rise = 139.0       # °C rise

single_point_limit = initial_temp + single_point_rise  # 202°C
average_limit = initial_temp + average_rise            # 160°C

print(f"\nASTM E119 Criteria:")
print(f"Initial temperature: {initial_temp}°C")
print(f"Single-point limit: {single_point_limit}°C (181°C rise)")
print(f"Average limit: {average_limit}°C (139°C rise)")

# Find when criteria are reached in simulation
single_point_time = None
average_time = None

for i, row in enumerate(data):
    time_min, _, _, _, T_avg, T_max = row
    
    if single_point_time is None and T_max >= single_point_limit:
        # Linear interpolation for better accuracy
        if i > 0:
            prev_time, _, _, _, _, prev_T_max = data[i-1]
            fraction = (single_point_limit - prev_T_max) / (T_max - prev_T_max)
            single_point_time = prev_time + fraction * (time_min - prev_time)
        else:
            single_point_time = time_min
        print(f"\nSingle-point criterion reached at {single_point_time:.1f} min")
        print(f"  T_max at that time: {T_max:.1f}°C")
    
    if average_time is None and T_avg >= average_limit:
        if i > 0:
            prev_time, _, _, _, prev_T_avg, _ = data[i-1]
            fraction = (average_limit - prev_T_avg) / (T_avg - prev_T_avg)
            average_time = prev_time + fraction * (time_min - prev_time)
        else:
            average_time = time_min
        print(f"\nAverage criterion reached at {average_time:.1f} min")
        print(f"  T_avg at that time: {T_avg:.1f}°C")
    
    if single_point_time is not None and average_time is not None:
        break

# If not reached, find when it would be reached by extrapolation
if single_point_time is None:
    print("\nSingle-point criterion NOT reached within simulation time")
    # Use last two points for linear extrapolation
    t2, _, _, _, _, T_max2 = data[-1]
    t1, _, _, _, _, T_max1 = data[-2]
    # Extrapolate: T = m*t + b
    m = (T_max2 - T_max1) / (t2 - t1)
    b = T_max1 - m * t1
    single_point_time = (single_point_limit - b) / m
    print(f"  Extrapolated single-point time: {single_point_time:.1f} min")

if average_time is None:
    print("\nAverage criterion NOT reached within simulation time")
    t2, _, _, _, T_avg2, _ = data[-1]
    t1, _, _, _, T_avg1, _ = data[-2]
    m = (T_avg2 - T_avg1) / (t2 - t1)
    b = T_avg1 - m * t1
    average_time = (average_limit - b) / m
    print(f"  Extrapolated average time: {average_time:.1f} min")

# Determine governing criterion (earlier)
gov_time_sim = min(single_point_time, average_time)
gov_criterion_sim = "single-point" if single_point_time < average_time else "average"

print(f"\nSimulation Results:")
print(f"  Single-point time: {single_point_time:.1f} min")
print(f"  Average time: {average_time:.1f} min")
print(f"  Governing criterion: {gov_criterion_sim} at {gov_time_sim:.1f} min")

# Test results from documents
test_single_point = 118  # minutes from test report
test_average = 163       # minutes from test report
test_gov_time = test_single_point  # Single-point governs per test report
gov_criterion_test = "single-point"

print(f"\nTest Results (from Red Butte report):")
print(f"  Single-point time: {test_single_point} min (at TC-6)")
print(f"  Average time: {test_average} min")
print(f"  Governing criterion: {gov_criterion_test} at {test_gov_time} min")

# Bianca's amended figure
bianca_single_point = 129  # from burn_data_original_vs_revised.csv

print(f"\nBianca's amended figure: {bianca_single_point} min")

# Get temperatures at governance time for comparison
# Find data point closest to governance time in simulation
closest_idx = min(range(len(data)), key=lambda i: abs(data[i][0] - gov_time_sim))
time_min, _, _, _, T_avg_sim, T_max_sim = data[closest_idx]

print(f"\nAt simulation governance time ({gov_time_sim:.1f} min):")
print(f"  T_max = {T_max_sim:.1f}°C")
print(f"  T_avg = {T_avg_sim:.1f}°C")
print(f"  Difference (T_max - T_avg) = {T_max_sim - T_avg_sim:.1f}°C")

# According to test report, at 118 min when single-point was reached:
# TC-6 was at 181°C rise (202°C absolute)
# Nine-point mean was at ~96°C rise (117°C absolute) - from test report Section 5.2
test_T_max_at_gov = 202.0  # °C (181°C rise + 21°C initial)
test_T_avg_at_gov = 117.0  # °C (96°C rise + 21°C initial) - approximate from report

print(f"\nAt test governance time ({test_gov_time} min):")
print(f"  T_max (TC-6) = {test_T_max_at_gov:.1f}°C")
print(f"  T_avg (9-TC mean) ≈ {test_T_avg_at_gov:.1f}°C")
print(f"  Difference (T_max - T_avg) ≈ {test_T_max_at_gov - test_T_avg_at_gov:.1f}°C")

# Compare the separations
test_separation = test_average - test_single_point
sim_separation = average_time - single_point_time

print(f"\nTime separation between criteria:")
print(f"  Test: {test_separation:.1f} min (163 - 118)")
print(f"  Simulation: {sim_separation:.1f} min")

# Calculate model error using certified D value
D = test_single_point  # 118 min from certified test report
S = gov_time_sim       # Simulation prediction

E = S - D
print(f"\nModel Error Calculation:")
print(f"  D (certified test value) = {D} min")
print(f"  S (simulation prediction) = {S:.1f} min")
print(f"  E = S - D = {E:.1f} min")

# Calculate acceptance criterion per procedure: 10% of D
acceptance_criterion = 0.10 * D
print(f"\nAcceptance Criterion (per procedure):")
print(f"  10% of D = 0.10 × {D} = {acceptance_criterion:.1f} min")

# Calculate validation uncertainty per procedure
u_num = 4  # minutes - default from procedure
u_inp = 6  # minutes - default from procedure  
u_exp = 5  # minutes - default from procedure
u_val = math.sqrt(u_num**2 + u_inp**2 + u_exp**2)
print(f"\nValidation Uncertainty (per procedure):")
print(f"  u_num = ±{u_num} min (numerical)")
print(f"  u_inp = ±{u_inp} min (input)")
print(f"  u_exp = ±{u_exp} min (experimental)")
print(f"  u_val = sqrt({u_num}^2 + {u_inp}^2 + {u_exp}^2) = ±{u_val:.2f} min ≈ ±{round(u_val)} min")

# Compare error to criterion and uncertainty
print(f"\nComparisons:")
print(f"  |E| = {abs(E):.1f} min")
print(f"  Acceptance criterion = {acceptance_criterion:.1f} min")
print(f"  u_val = ±{u_val:.1f} min")
print(f"\n  Is |E| ≤ acceptance criterion? {abs(E) <= acceptance_criterion}")
print(f"  Is |E| ≤ u_val? {abs(E) <= u_val}")

# Largest prediction that would clear criterion
max_S_within_criterion = D + acceptance_criterion
print(f"\nLargest prediction S that would clear criterion:")
print(f"  S_max = D + 10%×D = {D} + {acceptance_criterion:.1f} = {max_S_within_criterion:.1f} min")

# What would Bianca's figure do to rating?
print(f"\nIf Bianca's figure ({bianca_single_point} min) were substantiated:")
print(f"  Would exceed 120 min (2-hour threshold) by {bianca_single_point - 120} min")
print(f"  Rating would increase from 1-hour to 2-hour (pending recertification)")

# Check if assembly in run matches certification
print(f"\nAssembly Match Check:")
print("  Simulation uses: OAS-WUI-01_revC (from case setup file)")
print("  Certification covers: Assembly from Red Butte test report")
print("  Need to verify geometry parameters match...")