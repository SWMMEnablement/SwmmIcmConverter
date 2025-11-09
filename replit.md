# SWMM to ICM Converter

## Overview

This project is a web-based tool built with Streamlit that converts SWMM (Storm Water Management Model) binary output files (.out) to ICM InfoWorks CSV format. The application allows users to upload SWMM output files, automatically detects available elements, and offers three conversion modes: single element extraction, batch conversion for multiple elements, and multi-variable extraction. Users can apply time filtering, resampling, and unit conversions before exporting formatted CSV files suitable for importing flow survey data into ICM InfoWorks for hydraulic model analysis and observed-predicted comparisons.

## Recent Changes (November 9, 2025)

### Features Implemented
1. **Automatic Element Discovery**: Application now automatically extracts and displays available nodes and links from uploaded SWMM files using swmmtoolbox.listdetail()
2. **Three Conversion Modes**:
   - Single Element: Extract one variable from one element
   - Batch Conversion: Extract same variable from multiple elements in one CSV
   - Multiple Variables: Extract multiple variables from one element as columns
3. **Time Filtering**: Optional time range filtering to extract data for specific periods
4. **Data Resampling**: Support for resampling data to different time intervals (5min to 1D) with aggregation methods (mean, max, min, sum)
5. **Unit Conversion**: Built-in conversion for CFS↔CMS and Feet↔Meters
6. **Enhanced UI**: Radio button mode selection, multiselect for batch operations, improved layout

### Bug Fixes
- Fixed datetime conversion from timedelta(hours=...) to timedelta(minutes=...) to correctly process SWMM timestep indices

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: Streamlit web application framework
- **Rationale**: Streamlit provides rapid development of data-centric web applications with minimal frontend code, ideal for scientific/engineering tools
- **Layout**: Wide layout configuration for better data visualization and form controls
- **User Interface Components**:
  - File uploader for SWMM .out files
  - Column-based layout for organized data selection
  - Dropdown selectors for element types and variables
  - Dynamic form controls based on user selections

### Data Processing Pipeline
- **SWMM Data Extraction**: Uses swmmtoolbox library to read binary SWMM output files
- **Temporary File Handling**: Uploaded files are stored in temporary files for processing, then cleaned up
- **Data Transformation**: Pandas DataFrames for time series manipulation and formatting
- **Time Series Management**: Converts SWMM time steps to absolute datetime values using configurable start times
- **Rationale**: This pipeline architecture separates file handling, data extraction, and formatting concerns for maintainability

### Data Format Conversion
- **Input Format**: SWMM binary output files (.out)
- **Output Format**: ICM InfoWorks CSV format with specific structure:
  - Global metadata section (event name, type, units)
  - Local metadata section (location, sensor information)
  - Time series data with DateTime and Value columns
- **Variable Mapping**: Supports multiple SWMM variables for both links and nodes:
  - Links: Flow Rate, Depth, Velocity, Volume, Capacity
  - Nodes: Total Inflow/Outflow, Flooding Loss, Depth, Head
- **Rationale**: ICM InfoWorks requires specific CSV structure for flow survey import; format conversion ensures compatibility

### File Management
- **Temporary File Strategy**: Uses Python's tempfile module to handle uploaded files safely
- **Cleanup**: Temporary files are managed to prevent disk space issues
- **Rationale**: Streamlit's file uploader provides byte streams; temporary files allow swmmtoolbox to read binary data

## External Dependencies

### Core Libraries
- **Streamlit**: Web application framework for the user interface
- **swmmtoolbox**: Specialized library for reading and extracting data from SWMM binary output files
- **pandas**: Data manipulation and DataFrame operations for time series handling
- **Python datetime**: Time series conversion and datetime arithmetic

### File Format Dependencies
- **Input**: SWMM binary output format (.out files)
- **Output**: CSV format conforming to ICM InfoWorks flow survey import specifications

### No Database or Authentication
- Application operates as a stateless file conversion tool
- No persistent data storage required
- No user authentication or session management
- Each conversion is independent and temporary