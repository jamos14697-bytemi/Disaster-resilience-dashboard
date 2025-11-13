import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- CLEANED AND STANDARDIZED DATA ---
# Data has been cleaned from the raw "Tafea Province" file:
# 1. Text (Yes/No) converted to binary (1/0).
# 2. Focus on 8 Area Councils with the most complete data.
# 3. New metrics reflecting the raw data columns are used.
# Inverse metrics (Issues) are now clearly labeled with '(Issue)'.
data = {
    'Area Council': [
        'West Tanna', 'South West Tanna', 'Central Tanna', 'Vermali', 
        'Central Malekula', 'North West Malekula', 'South Santo', 'West Malo'
    ],
    # --- Prepareness Metrics (Max Score: 6) ---
    'Has Disaster Plan': [1, 1, 1, 1, 1, 1, 0, 0],
    'Has Evacuation Center': [1, 1, 1, 0, 1, 1, 0, 0],
    'Has Evac Mgt Plan': [1, 1, 1, 0, 1, 1, 0, 0],
    'Has Prep Activities': [1, 1, 1, 1, 1, 1, 0, 0],
    'Community Profiling': [0, 1, 1, 0, 0, 0, 0, 0],
    'Vulnerability Assessment': [0, 1, 1, 0, 0, 0, 0, 0],

    # --- Response Metrics (Max Score: 4) ---
    'AC Admin Relationship': [1, 1, 1, 1, 1, 1, 0, 0], # Good metric
    'No AC Relationship (Issue)': [0, 0, 0, 0, 0, 0, 1, 1], # Inverse metric
    'No Training on Forms (Issue)': [1, 0, 1, 1, 0, 1, 0, 0], # Inverse metric
    'Comm Problem (Issue)': [1, 0, 0, 1, 1, 1, 0, 1], # Inverse metric

    # --- Post Disaster Metrics (Max Score: 4) ---
    'Has Final Report Copy': [0, 1, 1, 0, 0, 0, 0, 1], # Good metric
    'No Assessment Form (Issue)': [1, 0, 1, 1, 0, 1, 0, 0], # Inverse metric
    'Unknown Report Recipient (Issue)': [1, 0, 1, 0, 1, 0, 0, 0], # Inverse metric
    'Hard to Disseminate (Issue)': [0, 1, 0, 1, 0, 1, 0, 1] # Inverse metric
}

# Convert dictionary to a DataFrame
df = pd.DataFrame(data)

# --- Define Metric Groups (Pillars) ---
prep_metrics = [
    'Has Disaster Plan', 'Has Evacuation Center', 'Has Evac Mgt Plan', 
    'Has Prep Activities', 'Community Profiling', 'Vulnerability Assessment'
]
response_metrics = [
    'AC Admin Relationship', 'No AC Relationship (Issue)', 
    'No Training on Forms (Issue)', 'Comm Problem (Issue)'
]
post_disaster_metrics = [
    'Has Final Report Copy', 'No Assessment Form (Issue)', 
    'Unknown Report Recipient (Issue)', 'Hard to Disseminate (Issue)'
]

# List of all metrics that are INVERSE (1 = Bad, 0 = Good)
inverse_metrics = [
    'No AC Relationship (Issue)', 'No Training on Forms (Issue)', 
    'Comm Problem (Issue)', 'No Assessment Form (Issue)', 
    'Unknown Report Recipient (Issue)', 'Hard to Disseminate (Issue)'
]

# --- Essential Feature: Calculate Aggregated Scores ---

# 1. Normalize Inverse Metrics: A score of 1 in an 'Issue' column is bad, so we invert it (1 -> 0, 0 -> 1) 
# We create a new column for the score calculation: 'Metric Name (Score)'
for col in inverse_metrics:
    score_col_name = col.replace('(Issue)', '(Score)')
    df[score_col_name] = 1 - df[col]

# 2. Define the new list of columns to sum for each pillar score (using the new normalized score columns)
prep_cols_for_sum = prep_metrics
response_cols_for_sum = ['AC Admin Relationship'] + [col.replace('(Issue)', '(Score)') for col in response_metrics if '(Issue)' in col]
post_disaster_cols_for_sum = ['Has Final Report Copy'] + [col.replace('(Issue)', '(Score)') for col in post_disaster_metrics if '(Issue)' in col]

# 3. Calculate Pillar Scores
df['Prepareness Score'] = df[prep_cols_for_sum].sum(axis=1)
df['Response Score'] = df[response_cols_for_sum].sum(axis=1)
df['Post Disaster Score'] = df[post_disaster_cols_for_sum].sum(axis=1)

# 4. Calculate Overall Resilience Score and MAX_SCORE
df['Overall Resilience Score'] = df['Prepareness Score'] + df['Response Score'] + df['Post Disaster Score']
MAX_SCORE = len(prep_metrics) + len(response_cols_for_sum) + len(post_disaster_cols_for_sum)

# Calculate resilience percentage for use in the gauge
df['Resilience %'] = (df['Overall Resilience Score'] / MAX_SCORE) * 100

# --- Streamlit App Setup ---
st.set_page_config(
    page_title="Disaster Resilience Dashboard", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

st.title("Area Council Disaster Resilience Scorecard")
st.markdown("Data based on cleaned CDCCC raw data. Use the sidebar for general filtering.")

# --- Sidebar Filters (Primary Filter for Detailed Tabs) ---
st.sidebar.header("Filter & Settings (For Detailed Tabs)")

# Multi-select for Area Councils
selected_councils = st.sidebar.multiselect(
    "Select Area Council(s) for Detail Tab Comparison:",
    options=df['Area Council'].unique(),
    default=['West Tanna', 'Central Tanna', 'Central Malekula']
)

# Filter the DataFrame based on sidebar selection
df_filtered = df[df['Area Council'].isin(selected_councils)].copy() # Used for detailed tabs

# --- Helper Functions for Visualization ---

def create_gauge_chart(df_to_use):
    """Generates a list of gauge charts showing Resilience % for selected ACs."""
    
    if df_to_use.empty:
        st.info("Select Area Councils in the filter above to see the Resilience Gauges.")
        return

    # FIX: Reset the index of the filtered DataFrame to ensure sequential indices (0, 1, 2, ...) 
    # for safe column access. The IndexError occurred because filtered data retained original indices.
    df_to_use = df_to_use.reset_index(drop=True)

    # Use Streamlit columns to display gauges side-by-side
    cols = st.columns(len(df_to_use))

    for i, row in df_to_use.iterrows():
        council_name = row['Area Council']
        resilience_percent = row['Resilience %']
        
        # Color scale for the gauge (Green for high, Yellow for mid, Red for low)
        if resilience_percent >= 70:
            bar_color = "darkgreen"
        elif resilience_percent >= 40:
            bar_color = "gold"
        else:
            bar_color = "red"
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = resilience_percent,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': f"**{council_name}** Resilience", 'font': {'size': 18}},
            number = {'suffix': "%", 'font': {'size': 24}},
            gauge = {
                'shape': "angular",
                'axis': {'range': [None, 100], 'tickvals': [0, 25, 50, 75, 100], 'tickwidth': 1, 'tickcolor': "darkgray"},
                'bar': {'color': bar_color, 'line': {'color': "darkslategray", 'width': 2}},
                'bgcolor': "white",
                'borderwidth': 2,
                'bordercolor': "gray",
                'steps': [
                    {'range': [0, 40], 'color': "rgba(255, 0, 0, 0.2)"},   # Red Zone
                    {'range': [40, 70], 'color': "rgba(255, 255, 0, 0.2)"}, # Yellow Zone
                    {'range': [70, 100], 'color': "rgba(0, 128, 0, 0.2)"}  # Green Zone
                ],
                'threshold': {
                    'line': {'color': "black", 'width': 4},
                    'thickness': 0.75,
                    'value': 100 
                }
            }
        ))
        
        # Make the gauge fit nicely in the column
        fig.update_layout(height=250, margin=dict(t=50, b=10, l=10, r=10))
        cols[i].plotly_chart(fig, use_container_width=True)


def create_pillar_chart(df_to_use, metrics, title, max_score_val):
    """Generates a grouped bar chart for a set of metrics."""
    if df_to_use.empty:
        st.warning("Please select at least one Area Council to display the data.")
        return

    # Convert the wide data format to long format for Plotly
    df_melted = df_to_use.melt(
        id_vars='Area Council', 
        value_vars=metrics, 
        var_name='Metric', 
        value_name='Score'
    )
    
    fig = px.bar(
        df_melted, 
        x='Metric', 
        y='Score', 
        color='Area Council',
        barmode='group',
        text='Score',
        title=f"**{title} Comparison**",
        height=500,
        color_discrete_sequence=px.colors.qualitative.Bold
    )
    
    fig.update_layout(
        xaxis_title="Resilience Metric", 
        yaxis_title="Score (1=Yes, 0=No)",
        yaxis_tickvals=[0, 1],
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

def create_aggregate_ranking(df_full):
    """Generates a chart showing the overall resilience score and ranking."""
    st.header("Overall Resilience Ranking (All ACs)")
    st.markdown(f"Maximum possible score is **{MAX_SCORE}** (100% Resilience).")

    # Sort the full dataframe to establish ranking
    df_ranked = df_full.sort_values(by='Overall Resilience Score', ascending=False).reset_index(drop=True)
    df_ranked['Rank'] = df_ranked.index + 1
    
    # Calculate percentage score
    df_ranked['Resilience %'] = (df_ranked['Overall Resilience Score'] / MAX_SCORE) * 100
    
    # Visualization: Overall Score
    fig = px.bar(
        df_ranked, 
        x='Area Council', 
        y='Overall Resilience Score', 
        color='Resilience %',
        color_continuous_scale=px.colors.sequential.Teal,
        title="Overall Resilience Score (Higher is Better)",
        height=450,
        hover_data={'Rank': True, 'Resilience %': ':.1f'}
    )
    
    fig.update_layout(xaxis={'categoryorder':'array', 'categoryarray':df_ranked['Area Council']})
    fig.update_yaxes(range=[0, MAX_SCORE])
    st.plotly_chart(fig, use_container_width=True)
    
    # Display the ranking table for quick reference
    st.dataframe(
        df_ranked[['Rank', 'Area Council', 'Overall Resilience Score', 'Prepareness Score', 'Response Score', 'Post Disaster Score', 'Resilience %']]
        .style.format({'Overall Resilience Score': '{:.0f}', 'Resilience %': '{:.1f}%'})
    )

def create_pillar_comparison_chart(df_to_use):
    """Generates a radial chart to compare councils across the three pillars."""
    
    if df_to_use.empty:
        st.info("Select Area Councils in the filter above to see the Pillar Performance Comparison Chart.")
        return

    st.header("Pillar Performance Comparison (Selected ACs)")
    st.markdown("This chart highlights balanced performance vs. specialization (e.g., strong Prepareness but weak Response).")

    # Select only the score columns and melt
    df_pillars = df_to_use[['Area Council', 'Prepareness Score', 'Response Score', 'Post Disaster Score']].melt(
        id_vars='Area Council', 
        var_name='Pillar', 
        value_name='Total Score'
    )
    
    # Radar Chart
    fig = px.line_polar(
        df_pillars, 
        r='Total Score', 
        theta='Pillar', 
        color='Area Council', 
        line_close=True,
        title="Pillar Performance Radar Chart",
        height=600,
        color_discrete_sequence=px.colors.qualitative.D3
    )

    # Set the range of the radial axis to the maximum possible pillar score (6 for Prep, 4 for Resp/Post)
    fig.update_polars(radialaxis=dict(visible=True, range=[0, 6]))
    st.plotly_chart(fig, use_container_width=True)
    
def create_bottleneck_ranking_chart(df_full):
    """Generates a chart showing the frequency of issues (bottlenecks) across all ACs."""
    st.header("Bottleneck Frequency Ranking (All ACs)")
    st.markdown("This chart identifies the most common issues (where the score is 1) across all Area Councils, indicating systemic gaps.")

    # 1. Select only the inverse metrics (where 1 means an issue exists)
    issues_df = df_full[inverse_metrics].copy()
    
    # 2. Calculate the total count of each issue across all 8 Area Councils
    # axis=0 means summing down the rows (i.e., across all Area Councils)
    bottleneck_counts = issues_df.sum(axis=0).sort_values(ascending=False).reset_index()
    bottleneck_counts.columns = ['Bottleneck Metric', 'Frequency (Count of ACs)']
    
    # Clean up the metric names for the chart
    bottleneck_counts['Bottleneck Metric'] = bottleneck_counts['Bottleneck Metric'].str.replace(' (Issue)', '', regex=False)
    
    # 3. Visualization
    fig = px.bar(
        bottleneck_counts,
        x='Frequency (Count of ACs)',
        y='Bottleneck Metric',
        orientation='h', # Horizontal bar chart is clearer for long labels
        color='Frequency (Count of ACs)',
        color_continuous_scale=px.colors.sequential.Reds_r, # Red scale to denote issues/risk
        title="Most Frequent Bottlenecks (Out of 8 Area Councils)",
        height=500
    )

    fig.update_layout(
        yaxis={'categoryorder':'total ascending'}, # Puts the highest frequency at the top
        xaxis_title="Number of Area Councils Facing This Issue"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    st.subheader("High-Issue Area Councils")
    st.markdown("Area Councils with the highest total number of issues (sum of all '1's in the Issue columns):")
    
    # Calculate Total Issues per AC 
    df_full['Total Issues'] = df_full[inverse_metrics].sum(axis=1)
    df_issue_summary = df_full[['Area Council', 'Total Issues']].sort_values(by='Total Issues', ascending=False)
    
    st.dataframe(df_issue_summary, hide_index=True)


# --- Dashboard Layout: New Overview Tab and Existing Tabs ---
tab0, tab1, tab2, tab3, tab4 = st.tabs([
    "🌟 Executive Overview & Ranking", 
    "🛡️ Prepareness (Readiness & Gaps)", 
    "🚨 Response (Early Warning & Action)", 
    "📝 Post Disaster (Assessment & Reporting)",
    "🚧 Bottleneck & Gap Analysis" # NEW TAB
])

# 0. EXECUTIVE OVERVIEW TAB 
with tab0:
    st.header("Comparative Resilience Analysis")

    # 1. Gauge Chart Filter and Display
    st.subheader("1. Resilience Progress Gauges (Quick View)")
    selected_councils_gauge = st.multiselect(
        "Select Area Council(s) for Gauge Comparison:",
        options=df['Area Council'].unique(),
        default=['West Tanna', 'Central Tanna'], 
        key='gauge_selector'
    )
    df_gauge_filtered = df[df['Area Council'].isin(selected_councils_gauge)].copy()
    create_gauge_chart(df_gauge_filtered)
    st.divider()

    # 2. Pillar Comparison Filter and Display
    st.subheader("2. Pillar Performance Comparison (Radar)")
    selected_councils_radar = st.multiselect(
        "Select Area Council(s) for Pillar Comparison:",
        options=df['Area Council'].unique(),
        default=selected_councils, 
        key='radar_selector'
    )
    df_radar_filtered = df[df['Area Council'].isin(selected_councils_radar)].copy()
    create_pillar_comparison_chart(df_radar_filtered)
    st.divider()

    # 3. Overall Ranking (Global View - uses all data)
    create_aggregate_ranking(df)


# 1. PREPARENESS TAB (Detailed - Uses Sidebar Filter)
with tab1:
    st.header("Prepareness: Readiness and Resource Gaps")
    create_pillar_chart(df_filtered, prep_metrics, "Prepareness Metric Detail", 6)
    st.markdown(f"""
    * **Pillar Score Max:** 6. 
    * **Interpretation:** These metrics assess the foundational elements for disaster risk reduction, including planning, evacuation facilities, and foundational assessments.
    """)

# 2. RESPONSE TAB (Detailed - Uses Sidebar Filter)
with tab2:
    st.header("Response: Early Warning and Action")
    # Show all response metrics in the chart (including the inverse ones for raw visibility)
    create_pillar_chart(df_filtered, response_metrics, "Response Metric Detail", 4)
    st.markdown("""
    * **Pillar Score Max:** 4.
    * **Interpretation:** This pillar focuses on systems and training. 
        Note that metrics with **(Issue)** in the name are inverse indicators on the chart (1=Issue Exists), but are correctly inverted for the score calculation in the Overview.
    """)

# 3. POST DISASTER TAB (Detailed - Uses Sidebar Filter)
with tab3:
    st.header("Post Disaster: Assessment, Reporting, and Recovery")
    # Show all post disaster metrics in the chart (including the inverse ones for raw visibility)
    create_pillar_chart(df_filtered, post_disaster_metrics, "Post Disaster Metric Detail", 4)
    st.markdown("""
    * **Pillar Score Max:** 4.
    * **Interpretation:** These metrics look at assessment and reporting effectiveness. 
        Metrics with **(Issue)** in the name are inverse indicators on the chart (1=Bottleneck Exists), but are correctly inverted for the score calculation in the Overview.
    """)

# 4. BOTTLENECK & GAP ANALYSIS TAB (NEW)
with tab4:
    create_bottleneck_ranking_chart(df)


# --- Data Visibility ---
st.sidebar.divider()
st.sidebar.header("Raw Data Table")
st.sidebar.caption("The full dataset (without normalized score columns) is shown below.")
# Drop the calculated score columns to show a cleaner raw data view in the sidebar
columns_to_drop = [col for col in df.columns if '(Score)' in col] + ['Total Issues']
st.sidebar.dataframe(df.drop(columns=columns_to_drop, errors='ignore'))

st.divider()
st.subheader("Data Update Note")
st.info(
    f"The data driving this dashboard has been updated based on your raw input, focusing on 8 Area Councils and a total maximum score of **{MAX_SCORE}**."
    " All metrics and scoring logic are now aligned with the new, cleaned dataset."
)