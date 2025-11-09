import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from swmmtoolbox import swmmtoolbox
import tempfile
import os

st.set_page_config(page_title="SWMM to ICM Converter", layout="wide")

st.title("SWMM to ICM Output File Converter")
st.markdown("""
This tool converts SWMM binary output files (.out) to ICM InfoWorks CSV format for flow survey data import.
Upload your SWMM output file, select the data you want to extract, and download the formatted CSV for ICM.
""")

uploaded_file = st.file_uploader("Upload SWMM Output File (.out)", type=['out'])

if uploaded_file is not None:
    with tempfile.NamedTemporaryFile(delete=False, suffix='.out') as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_file_path = tmp_file.name
    
    st.success(f"File '{uploaded_file.name}' uploaded successfully!")
    
    try:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Data Selection")
            
            element_type = st.selectbox(
                "Select Element Type",
                ["Link", "Node"],
                help="Choose whether to extract data from a link (pipe/conduit) or node (junction/outfall)"
            )
            
            variable_options = {
                "Link": {
                    "Flow Rate": "Flow_rate",
                    "Flow Depth": "Flow_depth",
                    "Flow Velocity": "Flow_velocity",
                    "Flow Volume": "Flow_volume",
                    "Capacity": "Capacity"
                },
                "Node": {
                    "Total Inflow": "Total_inflow",
                    "Total Outflow": "Total_outflow",
                    "Flooding Loss": "Flooding_loss",
                    "Depth": "Depth",
                    "Head": "Head",
                    "Volume": "Volume"
                }
            }
            
            variable_name = st.selectbox(
                "Select Variable",
                list(variable_options[element_type].keys()),
                help="Choose the data variable to extract"
            )
            variable_code = variable_options[element_type][variable_name]
            
            element_id = st.text_input(
                f"{element_type} ID",
                placeholder=f"Enter {element_type} ID (e.g., Link1, J1)",
                help=f"Enter the exact {element_type} ID from your SWMM model"
            )
        
        with col2:
            st.subheader("Time Settings")
            
            start_date = st.date_input(
                "Simulation Start Date",
                value=datetime.now().date(),
                help="Select the date when your SWMM simulation started"
            )
            
            start_time = st.time_input(
                "Simulation Start Time",
                value=datetime.now().time().replace(hour=0, minute=0, second=0),
                help="Select the time when your SWMM simulation started"
            )
            
            start_datetime = datetime.combine(start_date, start_time)
            
            st.subheader("ICM Event Details")
            
            event_name = st.text_input(
                "Event Name",
                value="SWMM_Imported_Event",
                help="Name for the event in ICM"
            )
            
            data_type_map = {
                "Flow_rate": ("Flow", "cms"),
                "Flow_depth": ("Depth", "m"),
                "Flow_velocity": ("Velocity", "m/s"),
                "Flow_volume": ("Volume", "m3"),
                "Capacity": ("Capacity", "%"),
                "Total_inflow": ("Flow", "cms"),
                "Total_outflow": ("Flow", "cms"),
                "Flooding_loss": ("Flow", "cms"),
                "Depth": ("Depth", "m"),
                "Head": ("Head", "m"),
                "Volume": ("Volume", "m3")
            }
            
            default_type, default_unit = data_type_map.get(variable_code, ("Flow", "cms"))
            
            data_type = st.text_input(
                "Data Type",
                value=default_type,
                help="Type of data for ICM (e.g., Flow, Depth, Velocity)"
            )
            
            units = st.text_input(
                "Units",
                value=default_unit,
                help="Units for the data (e.g., cms, m, m/s)"
            )
        
        if st.button("Generate ICM CSV", type="primary", use_container_width=True):
            if not element_id:
                st.error(f"Please enter a {element_type} ID")
            else:
                try:
                    with st.spinner("Extracting data from SWMM output file..."):
                        element_type_lower = element_type.lower()
                        extraction_string = f"{element_type_lower},{element_id},{variable_code}"
                        
                        data = swmmtoolbox.extract(tmp_file_path, extraction_string)
                        
                        if data.empty:
                            st.error(f"No data found for {element_type} ID '{element_id}'. Please check the ID and try again.")
                        else:
                            data.index = [start_datetime + timedelta(minutes=float(i)) for i in data.index]
                            data.columns = ['Value']
                            
                            csv_lines = [
                                ';;InfoWorks Data Import File',
                                'Global',
                                f'Name,{event_name}',
                                f'Type,{data_type}',
                                f'Units,{units}',
                                'Local',
                                f'Location,{element_id}',
                                'Sensor,SWMM_Output',
                                'DateTime,Value'
                            ]
                            
                            for dt, value in data.iterrows():
                                csv_lines.append(f"{dt.strftime('%Y-%m-%d %H:%M:%S')},{value['Value']:.6f}")
                            
                            csv_content = '\n'.join(csv_lines)
                            
                            st.success("✅ ICM CSV file generated successfully!")
                            
                            col_preview, col_download = st.columns([2, 1])
                            
                            with col_preview:
                                st.subheader("Data Preview")
                                st.dataframe(
                                    data.head(20),
                                    use_container_width=True,
                                    height=400
                                )
                                st.caption(f"Showing first 20 of {len(data)} data points")
                            
                            with col_download:
                                st.subheader("Download")
                                
                                download_filename = f"ICM_{element_id}_{variable_code}.csv"
                                
                                st.download_button(
                                    label="Download ICM CSV",
                                    data=csv_content,
                                    file_name=download_filename,
                                    mime="text/csv",
                                    use_container_width=True
                                )
                                
                                st.metric("Total Data Points", len(data))
                                st.metric("Start Time", data.index[0].strftime('%Y-%m-%d %H:%M:%S'))
                                st.metric("End Time", data.index[-1].strftime('%Y-%m-%d %H:%M:%S'))
                            
                            with st.expander("View CSV Content (first 30 lines)"):
                                st.code('\n'.join(csv_lines[:30]), language='csv')
                
                except Exception as e:
                    st.error(f"Error extracting data: {str(e)}")
                    st.info(f"Make sure the {element_type} ID '{element_id}' exists in your SWMM model and the variable '{variable_name}' is available.")
    
    except Exception as e:
        st.error(f"Error reading SWMM file: {str(e)}")
    
    finally:
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

else:
    st.info("👆 Upload a SWMM output file (.out) to begin")
    
    with st.expander("ℹ️ How to use this tool"):
        st.markdown("""
        ### Step-by-step guide:
        
        1. **Upload** your SWMM binary output file (.out)
        2. **Select** the element type (Link or Node) and variable you want to extract
        3. **Enter** the specific element ID from your SWMM model
        4. **Set** the simulation start date and time
        5. **Customize** the event name and units if needed
        6. **Generate** and download the ICM-formatted CSV file
        7. **Import** the CSV file into ICM InfoWorks as a flow survey event
        
        ### Common Variables:
        
        **Links (Pipes/Conduits):**
        - Flow Rate: Water flow through the pipe
        - Flow Depth: Water depth in the pipe
        - Flow Velocity: Water velocity in the pipe
        
        **Nodes (Junctions/Outfalls):**
        - Total Inflow: Total water entering the node
        - Depth: Water depth at the node
        - Head: Hydraulic head at the node
        
        ### ICM Import:
        
        Once you have the CSV file, you can import it into ICM InfoWorks as a flow survey event
        for observed-predicted comparisons with your ICM simulations.
        """)
