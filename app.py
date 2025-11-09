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
        with st.spinner("Reading available elements from SWMM file..."):
            try:
                nodes_df = swmmtoolbox.listdetail(tmp_file_path, 'node')
                links_df = swmmtoolbox.listdetail(tmp_file_path, 'link')
                
                available_nodes = nodes_df.index.tolist() if not nodes_df.empty else []
                available_links = links_df.index.tolist() if not links_df.empty else []
            except Exception as e:
                st.warning(f"Could not automatically list elements: {str(e)}")
                available_nodes = []
                available_links = []
        
        preset_templates = {
            "None": {
                "description": "Configure manually"
            },
            "Link Flow Survey": {
                "description": "Extract flow rate from selected links",
                "mode": "Batch Conversion",
                "element_type": "Link",
                "variable": "Flow Rate",
                "resample": True,
                "resample_interval": "15min",
                "resample_method": "mean"
            },
            "Node Depth Monitoring": {
                "description": "Extract depth from selected nodes",
                "mode": "Batch Conversion",
                "element_type": "Node",
                "variable": "Depth",
                "resample": True,
                "resample_interval": "10min",
                "resample_method": "max"
            },
            "Link Hydraulics": {
                "description": "Extract flow, depth, and velocity from a single link",
                "mode": "Multiple Variables",
                "element_type": "Link",
                "variables": ["Flow Rate", "Flow Depth", "Flow Velocity"]
            },
            "Node Hydraulics": {
                "description": "Extract inflow, depth, and head from a single node",
                "mode": "Multiple Variables",
                "element_type": "Node",
                "variables": ["Total Inflow", "Depth", "Head"]
            }
        }
        
        selected_template = st.selectbox(
            "Quick Setup Template",
            list(preset_templates.keys()),
            help="Choose a preset template for common ICM import scenarios"
        )
        
        if selected_template != "None":
            template = preset_templates[selected_template]
            st.info(f"📋 Template: {template['description']}")
            conversion_mode = template.get('mode', 'Single Element')
            default_element_type = template.get('element_type', 'Link')
            st.caption(f"Mode: {conversion_mode} | Element Type: {default_element_type}")
        else:
            conversion_mode = st.radio(
                "Conversion Mode",
                ["Single Element", "Batch Conversion", "Multiple Variables"],
                help="Choose how to extract data from the SWMM file",
                horizontal=True
            )
            default_element_type = None
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Data Selection")
            
            if default_element_type:
                element_type_options = ["Link", "Node"]
                default_index = element_type_options.index(default_element_type)
                element_type = st.selectbox(
                    "Select Element Type",
                    element_type_options,
                    index=default_index,
                    help="Choose whether to extract data from a link (pipe/conduit) or node (junction/outfall)"
                )
            else:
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
            
            available_elements = available_links if element_type == "Link" else available_nodes
            
            if conversion_mode == "Single Element":
                if available_elements:
                    element_id = st.selectbox(
                        f"{element_type} ID",
                        available_elements,
                        help=f"Select the {element_type} ID from your SWMM model"
                    )
                else:
                    element_id = st.text_input(
                        f"{element_type} ID",
                        placeholder=f"Enter {element_type} ID (e.g., Link1, J1)",
                        help=f"Enter the exact {element_type} ID from your SWMM model"
                    )
                
                variable_name = st.selectbox(
                    "Select Variable",
                    list(variable_options[element_type].keys()),
                    help="Choose the data variable to extract"
                )
                variable_code = variable_options[element_type][variable_name]
            
            elif conversion_mode == "Batch Conversion":
                if available_elements:
                    selected_elements = st.multiselect(
                        f"Select {element_type}s",
                        available_elements,
                        help=f"Choose multiple {element_type}s to extract"
                    )
                else:
                    element_ids_input = st.text_area(
                        f"{element_type} IDs (one per line)",
                        placeholder=f"Link1\nLink2\nLink3",
                        help=f"Enter {element_type} IDs, one per line"
                    )
                    selected_elements = [e.strip() for e in element_ids_input.split('\n') if e.strip()]
                
                var_list = list(variable_options[element_type].keys())
                if selected_template != "None" and "variable" in preset_templates[selected_template]:
                    default_var = preset_templates[selected_template]["variable"]
                    if default_var in var_list:
                        default_var_index = var_list.index(default_var)
                        variable_name = st.selectbox(
                            "Select Variable",
                            var_list,
                            index=default_var_index,
                            help="Choose the data variable to extract for all elements"
                        )
                    else:
                        variable_name = st.selectbox(
                            "Select Variable",
                            var_list,
                            help="Choose the data variable to extract for all elements"
                        )
                else:
                    variable_name = st.selectbox(
                        "Select Variable",
                        var_list,
                        help="Choose the data variable to extract for all elements"
                    )
                variable_code = variable_options[element_type][variable_name]
            
            else:
                if available_elements:
                    element_id = st.selectbox(
                        f"{element_type} ID",
                        available_elements,
                        help=f"Select the {element_type} ID from your SWMM model"
                    )
                else:
                    element_id = st.text_input(
                        f"{element_type} ID",
                        placeholder=f"Enter {element_type} ID (e.g., Link1, J1)",
                        help=f"Enter the exact {element_type} ID from your SWMM model"
                    )
                
                if selected_template != "None" and "variables" in preset_templates[selected_template]:
                    default_vars = preset_templates[selected_template]["variables"]
                    selected_variables = st.multiselect(
                        "Select Variables",
                        list(variable_options[element_type].keys()),
                        default=default_vars,
                        help="Choose multiple variables to include as columns"
                    )
                else:
                    selected_variables = st.multiselect(
                        "Select Variables",
                        list(variable_options[element_type].keys()),
                        help="Choose multiple variables to include as columns"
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
            
            if conversion_mode in ["Single Element", "Batch Conversion"]:
                use_time_filter = st.checkbox("Filter by Time Range", value=False)
                
                if use_time_filter:
                    filter_col1, filter_col2 = st.columns(2)
                    with filter_col1:
                        filter_start = st.time_input("Start Time", value=datetime.now().time().replace(hour=0, minute=0))
                    with filter_col2:
                        filter_end = st.time_input("End Time", value=datetime.now().time().replace(hour=23, minute=59))
                
                template_resample = False
                if selected_template != "None" and "resample" in preset_templates[selected_template]:
                    template_resample = preset_templates[selected_template].get("resample", False)
                
                use_resampling = st.checkbox("Resample Data", value=template_resample)
                
                if use_resampling:
                    intervals = ["5min", "10min", "15min", "30min", "1H", "2H", "6H", "12H", "1D"]
                    default_interval = "15min"
                    if selected_template != "None" and "resample_interval" in preset_templates[selected_template]:
                        default_interval = preset_templates[selected_template]["resample_interval"]
                    
                    interval_index = intervals.index(default_interval) if default_interval in intervals else 0
                    
                    resample_interval = st.selectbox(
                        "Resample Interval",
                        intervals,
                        index=interval_index,
                        help="Choose time interval for resampling"
                    )
                    
                    methods = ["mean", "max", "min", "sum"]
                    default_method = "mean"
                    if selected_template != "None" and "resample_method" in preset_templates[selected_template]:
                        default_method = preset_templates[selected_template]["resample_method"]
                    
                    method_index = methods.index(default_method) if default_method in methods else 0
                    
                    resample_method = st.selectbox(
                        "Aggregation Method",
                        methods,
                        index=method_index,
                        help="How to aggregate values"
                    )
            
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
            
            if conversion_mode == "Multiple Variables":
                st.info("Units and data types will be set automatically for each variable")
            else:
                if conversion_mode == "Single Element":
                    default_type, default_unit = data_type_map.get(variable_code, ("Flow", "cms"))
                else:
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
            
            use_unit_conversion = st.checkbox("Convert Units", value=False)
            
            if use_unit_conversion:
                conversion_type = st.selectbox(
                    "Conversion Type",
                    ["CFS to CMS", "CMS to CFS", "Feet to Meters", "Meters to Feet"],
                    help="Select unit conversion"
                )
        
        if st.button("Generate ICM CSV", type="primary", use_container_width=True):
            try:
                with st.spinner("Extracting data from SWMM output file..."):
                    
                    if conversion_mode == "Single Element":
                        if not element_id:
                            st.error(f"Please enter a {element_type} ID")
                        else:
                            element_type_lower = element_type.lower()
                            extraction_string = f"{element_type_lower},{element_id},{variable_code}"
                            
                            data = swmmtoolbox.extract(tmp_file_path, extraction_string)
                            
                            if data.empty:
                                st.error(f"No data found for {element_type} ID '{element_id}'. Please check the ID and try again.")
                            else:
                                data.index = [start_datetime + timedelta(minutes=float(i)) for i in data.index]
                                data.columns = ['Value']
                                
                                if use_time_filter:
                                    filter_start_dt = datetime.combine(start_date, filter_start)
                                    filter_end_dt = datetime.combine(start_date, filter_end)
                                    data = data[(data.index >= filter_start_dt) & (data.index <= filter_end_dt)]
                                
                                if use_resampling:
                                    data = data.resample(resample_interval).agg(resample_method)
                                
                                if use_unit_conversion:
                                    if conversion_type == "CFS to CMS":
                                        data['Value'] = data['Value'] * 0.028316847
                                    elif conversion_type == "CMS to CFS":
                                        data['Value'] = data['Value'] / 0.028316847
                                    elif conversion_type == "Feet to Meters":
                                        data['Value'] = data['Value'] * 0.3048
                                    elif conversion_type == "Meters to Feet":
                                        data['Value'] = data['Value'] / 0.3048
                                
                                if data.empty:
                                    st.warning("⚠️ No data remaining after applying time filters and resampling. Try adjusting your filter settings.")
                                else:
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
                    
                    elif conversion_mode == "Batch Conversion":
                        if not selected_elements:
                            st.error(f"Please select at least one {element_type}")
                        else:
                            csv_lines = [';;InfoWorks Data Import File']
                            elements_with_data = 0
                            
                            for elem_id in selected_elements:
                                element_type_lower = element_type.lower()
                                extraction_string = f"{element_type_lower},{elem_id},{variable_code}"
                                
                                try:
                                    data = swmmtoolbox.extract(tmp_file_path, extraction_string)
                                    
                                    if not data.empty:
                                        data.index = [start_datetime + timedelta(minutes=float(i)) for i in data.index]
                                        data.columns = ['Value']
                                        
                                        if use_time_filter:
                                            filter_start_dt = datetime.combine(start_date, filter_start)
                                            filter_end_dt = datetime.combine(start_date, filter_end)
                                            data = data[(data.index >= filter_start_dt) & (data.index <= filter_end_dt)]
                                        
                                        if use_resampling:
                                            data = data.resample(resample_interval).agg(resample_method)
                                        
                                        if use_unit_conversion:
                                            if conversion_type == "CFS to CMS":
                                                data['Value'] = data['Value'] * 0.028316847
                                            elif conversion_type == "CMS to CFS":
                                                data['Value'] = data['Value'] / 0.028316847
                                            elif conversion_type == "Feet to Meters":
                                                data['Value'] = data['Value'] * 0.3048
                                            elif conversion_type == "Meters to Feet":
                                                data['Value'] = data['Value'] / 0.3048
                                        
                                        if not data.empty:
                                            csv_lines.extend([
                                                'Global',
                                                f'Name,{event_name}_{elem_id}',
                                                f'Type,{data_type}',
                                                f'Units,{units}',
                                                'Local',
                                                f'Location,{elem_id}',
                                                'Sensor,SWMM_Output',
                                                'DateTime,Value'
                                            ])
                                            
                                            for dt, value in data.iterrows():
                                                csv_lines.append(f"{dt.strftime('%Y-%m-%d %H:%M:%S')},{value['Value']:.6f}")
                                            elements_with_data += 1
                                        else:
                                            st.warning(f"⚠️ No data for {elem_id} after filtering/resampling")
                                    else:
                                        st.warning(f"⚠️ No data found for {elem_id}. Check if the element ID exists in your SWMM model.")
                                except Exception as e:
                                    st.warning(f"Could not extract data for {elem_id}: {str(e)}")
                            
                            if elements_with_data > 0:
                                csv_content = '\n'.join(csv_lines)
                                
                                st.success(f"✅ ICM CSV file generated for {elements_with_data} of {len(selected_elements)} elements!")
                                
                                st.download_button(
                                    label="Download Batch ICM CSV",
                                    data=csv_content,
                                    file_name=f"ICM_Batch_{element_type}_{variable_code}.csv",
                                    mime="text/csv",
                                    use_container_width=True
                                )
                                
                                with st.expander("View CSV Content (first 50 lines)"):
                                    st.code('\n'.join(csv_lines[:50]), language='csv')
                            else:
                                st.error(f"❌ No data extracted for any of the selected {element_type}s. Please check your element IDs and try again.")
                    
                    else:
                        if not element_id:
                            st.error(f"Please enter a {element_type} ID")
                        elif not selected_variables:
                            st.error("Please select at least one variable")
                        else:
                            element_type_lower = element_type.lower()
                            all_data = {}
                            
                            for var_name in selected_variables:
                                var_code = variable_options[element_type][var_name]
                                extraction_string = f"{element_type_lower},{element_id},{var_code}"
                                
                                try:
                                    data = swmmtoolbox.extract(tmp_file_path, extraction_string)
                                    
                                    if not data.empty:
                                        data.index = [start_datetime + timedelta(minutes=float(i)) for i in data.index]
                                        all_data[var_name] = data.iloc[:, 0]
                                except Exception as e:
                                    st.warning(f"Could not extract {var_name}: {str(e)}")
                            
                            if all_data:
                                combined_df = pd.DataFrame(all_data)
                                
                                csv_lines = [
                                    ';;InfoWorks Data Import File',
                                    'Global',
                                    f'Name,{event_name}',
                                    'Type,Multiple',
                                    'Local',
                                    f'Location,{element_id}',
                                    'Sensor,SWMM_Output',
                                    f"DateTime,{','.join(selected_variables)}"
                                ]
                                
                                for dt, row in combined_df.iterrows():
                                    values = ','.join([f"{v:.6f}" for v in row])
                                    csv_lines.append(f"{dt.strftime('%Y-%m-%d %H:%M:%S')},{values}")
                                
                                csv_content = '\n'.join(csv_lines)
                                
                                st.success("✅ Multi-variable ICM CSV file generated successfully!")
                                
                                col_preview, col_download = st.columns([2, 1])
                                
                                with col_preview:
                                    st.subheader("Data Preview")
                                    st.dataframe(
                                        combined_df.head(20),
                                        use_container_width=True,
                                        height=400
                                    )
                                    st.caption(f"Showing first 20 of {len(combined_df)} data points")
                                
                                with col_download:
                                    st.subheader("Download")
                                    
                                    download_filename = f"ICM_{element_id}_MultiVariable.csv"
                                    
                                    st.download_button(
                                        label="Download ICM CSV",
                                        data=csv_content,
                                        file_name=download_filename,
                                        mime="text/csv",
                                        use_container_width=True
                                    )
                                    
                                    st.metric("Total Data Points", len(combined_df))
                                    st.metric("Variables", len(selected_variables))
                                
                                with st.expander("View CSV Content (first 30 lines)"):
                                    st.code('\n'.join(csv_lines[:30]), language='csv')
                            else:
                                st.warning(f"⚠️ No data found for {element_type} '{element_id}' with the selected variables. Please check the element ID and try again.")
            
            except Exception as e:
                st.error(f"Error extracting data: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
    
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
        2. **Choose a preset template** (optional) for quick setup of common scenarios:
           - Link Flow Survey - Flow rate from multiple links
           - Node Depth Monitoring - Depth from multiple nodes
           - Link Hydraulics - Flow, depth, and velocity from a single link
           - Node Hydraulics - Inflow, depth, and head from a single node
        3. **Choose conversion mode:**
           - **Single Element**: Extract one variable from one element
           - **Batch Conversion**: Extract the same variable from multiple elements
           - **Multiple Variables**: Extract multiple variables from one element
        4. **Select** element(s) and variable(s) from dropdown lists
        5. **Set** the simulation start date and time
        6. **Optional:** Apply time filtering, resampling, or unit conversion
        7. **Generate** and download the ICM-formatted CSV file
        8. **Import** the CSV file into ICM InfoWorks as a flow survey event
        
        ### Common Variables:
        
        **Links (Pipes/Conduits):**
        - Flow Rate: Water flow through the pipe
        - Flow Depth: Water depth in the pipe
        - Flow Velocity: Water velocity in the pipe
        
        **Nodes (Junctions/Outfalls):**
        - Total Inflow: Total water entering the node
        - Depth: Water depth at the node
        - Head: Hydraulic head at the node
        
        ### Advanced Features:
        
        **Time Filtering**: Extract only data within a specific time range
        
        **Resampling**: Change the time interval of data (e.g., hourly instead of minute-by-minute)
        
        **Unit Conversion**: Automatically convert between CFS/CMS or Feet/Meters
        
        **Batch Mode**: Export multiple locations in a single CSV file
        
        **Multi-Variable**: Include multiple measurements (Flow, Depth, Velocity) as separate columns
        
        ### ICM Import:
        
        Once you have the CSV file, you can import it into ICM InfoWorks as a flow survey event
        for observed-predicted comparisons with your ICM simulations.
        """)
