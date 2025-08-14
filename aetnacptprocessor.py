import fitz  # PyMuPDF
import pandas as pd
import re
import os
import glob
import argparse
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple


class AetnaCompletePrecertProcessor:
    """
    A comprehensive processor for Aetna's Precertification List PDF.
    Extracts CPT/HCPCS codes, descriptions, and precertification requirements
    and organizes them into structured Excel files. Can also process CSV files
    to match codes and determine precertification requirements.
    """
    
    def __init__(self, pdf_path: str, output_dir: str = "output"):
        """Initialize the processor with the PDF path and output directory."""
        self.pdf_path = pdf_path
        self.output_dir = output_dir
        self.categories = {
            "services": [],
            "drugs": [],
            "blood_clotting": [],
            "special_programs": []
        }
        
        # Set up logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler("aetna_processor.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Create output directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
    
    def process_pdf(self) -> bool:
        """Process the PDF and extract all relevant information."""
        self.logger.info(f"Processing PDF: {self.pdf_path}")
        
        if not os.path.exists(self.pdf_path):
            self.logger.error(f"PDF file not found: {self.pdf_path}")
            return False
        
        try:
            doc = fitz.open(self.pdf_path)
            
            # Extract PDF metadata
            metadata = {
                "Title": "Aetna Precertification List",
                "Date Processed": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "PDF Version Date": self._extract_version_date(doc),
                "Total Pages": len(doc),
                "PDF File": os.path.basename(self.pdf_path)
            }
            
            self.logger.info(f"PDF has {len(doc)} pages")
            
            # Process each section of the PDF
            self._process_services_section(doc)
            self._process_drugs_section(doc)
            self._process_blood_clotting_section(doc)
            self._process_special_programs_section(doc)
            
            # Generate Excel outputs only (no HTML)
            excel_files = self._generate_excel_outputs(metadata)
            
            self.logger.info("PDF processing completed successfully")
            self._print_summary()
            
            doc.close()
            return True
            
        except Exception as e:
            self.logger.error(f"Error processing PDF: {str(e)}")
            return False
    
    def _extract_version_date(self, doc) -> str:
        """Extract the version date from the PDF."""
        text = ""
        for page in range(min(3, len(doc))):  # Check first 3 pages
            text += doc[page].get_text()
        
        # Look for date patterns like "Updated June 1, 2025"
        date_patterns = [
            r"Updated\s+([A-Za-z]+\s+\d+,\s+\d{4})",
            r"(\w+\s+\d+,\s+\d{4})",
            r"(\d{1,2}/\d{1,2}/\d{4})"
        ]
        
        for pattern in date_patterns:
            date_match = re.search(pattern, text)
            if date_match:
                return date_match.group(1)
        
        return "Unknown"
    
    def _process_services_section(self, doc) -> None:
        """Process the services section of the PDF."""
        self.logger.info("Processing services section...")
        
        # Services section typically starts around page 7 and goes to page 14
        service_pages = range(6, 15)  # 0-indexed
        
        for page_num in service_pages:
            if page_num >= len(doc):
                continue
                
            page = doc[page_num]
            text = page.get_text()
            lines = text.split('\n')
            
            current_procedure = ""
            current_codes = []
            
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                # Look for numbered procedure entries (e.g., "1. Inpatient confinements")
                procedure_match = re.match(r'^\d+\.\s+(.+)', line)
                if procedure_match:
                    # Save previous procedure if it exists
                    if current_procedure and current_codes:
                        self._add_service_entry(current_procedure, current_codes, text)
                    
                    current_procedure = procedure_match.group(1).strip()
                    current_codes = []
                    continue
                
                # Look for CPT/HCPCS codes
                if current_procedure:
                    # Extract codes from the line
                    codes_in_line = re.findall(r'\b([A-Z]?\d{4,5}[A-Z]?)\b', line)
                    if codes_in_line:
                        current_codes.extend(codes_in_line)
            
            # Don't forget the last procedure
            if current_procedure and current_codes:
                self._add_service_entry(current_procedure, current_codes, text)
    
    def _add_service_entry(self, procedure: str, codes: List[str], context: str) -> None:
        """Add a service entry to the categories."""
        # Determine precertification requirement
        precert_required = "Yes"  # Default for services section
        
        # Check for exceptions
        context_lower = context.lower()
        if "not required" in context_lower or "no precertification" in context_lower:
            precert_required = "No"
        
        # Extract notes
        notes = []
        if "commercial members" in context_lower:
            notes.append("Special requirements for commercial members")
        if "medicare advantage" in context_lower:
            notes.append("Special requirements for Medicare Advantage members")
        if "site of service" in context_lower:
            notes.append("Site of service review required")
        
        notes_str = "; ".join(notes)
        
        # Add each code as a separate entry
        for code in codes:
            if re.match(r'^[A-Z0-9]{4,6}$', code):  # Valid code format
                self.categories["services"].append({
                    "CPT/HCPCS Code": code,
                    "Description": procedure,
                    "Precertification Required": precert_required,
                    "Notes": notes_str,
                    "Category": "Services"
                })
    
    def _process_drugs_section(self, doc) -> None:
        """Process the drugs section of the PDF."""
        self.logger.info("Processing drugs section...")
        
        # Drugs section typically starts around page 18 and goes to page 30
        drug_pages = range(17, 31)  # 0-indexed
        
        for page_num in drug_pages:
            if page_num >= len(doc):
                continue
                
            page = doc[page_num]
            text = page.get_text()
            lines = text.split('\n')
            
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                # Look for drug name patterns with J-codes
                drug_match = re.match(r'^([A-Za-z0-9\-\s]+)\s*$$([^)]*[JQ]\d{4}[^)]*)$$', line)
                
                if drug_match:
                    drug_name = drug_match.group(1).strip()
                    code_info = drug_match.group(2).strip()
                    
                    # Extract J/Q codes
                    codes = re.findall(r'([JQ]\d{4,5})', code_info)
                    
                    # Look ahead for additional context
                    context_lines = lines[i:min(i+3, len(lines))]
                    context = ' '.join(context_lines).lower()
                    
                    # Determine precertification requirements
                    precert_required = "Yes"  # Default for drugs section
                    if "not required" in context or "no precertification" in context:
                        precert_required = "No"
                    
                    # Check for site of care requirements
                    site_of_care = "Yes" if "site of care" in context else "No"
                    
                    # Extract notes
                    notes = []
                    if "commercial" in context and "medicare" in context:
                        notes.append("Different requirements for Commercial vs Medicare plans")
                    elif "commercial" in context:
                        notes.append("Special requirements for Commercial plans")
                    elif "medicare" in context:
                        notes.append("Special requirements for Medicare plans")
                    
                    if "specialty" in context:
                        notes.append("Specialty drug")
                    
                    notes_str = "; ".join(notes)
                    
                    # Add each code as a separate entry
                    for code in codes:
                        self.categories["drugs"].append({
                            "CPT/HCPCS Code": code,
                            "Drug Name": drug_name,
                            "Description": f"{drug_name} ({code_info})",
                            "Precertification Required": precert_required,
                            "Site of Care Review": site_of_care,
                            "Notes": notes_str,
                            "Category": "Drugs"
                        })
    
    def _process_blood_clotting_section(self, doc) -> None:
        """Process the blood clotting factors section of the PDF."""
        self.logger.info("Processing blood clotting factors section...")
        
        # Blood clotting section typically around pages 15-17
        blood_pages = range(14, 18)  # 0-indexed
        
        for page_num in blood_pages:
            if page_num >= len(doc):
                continue
                
            page = doc[page_num]
            text = page.get_text()
            lines = text.split('\n')
            
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                # Look for drug name patterns with J-codes
                drug_match = re.match(r'^([A-Za-z0-9\-\s]+)\s*$$([JQ]\d{4,5})$$', line)
                
                if drug_match:
                    drug_name = drug_match.group(1).strip()
                    code = drug_match.group(2).strip()
                    
                    # Get description from the same line or next line
                    description = ""
                    remaining_line = line[drug_match.end():].strip()
                    if remaining_line:
                        description = remaining_line
                    elif i+1 < len(lines):
                        description = lines[i+1].strip()
                    
                    if not description:
                        description = "Blood clotting factor"
                    
                    self.categories["blood_clotting"].append({
                        "CPT/HCPCS Code": code,
                        "Drug Name": drug_name,
                        "Description": description,
                        "Precertification Required": "Yes",
                        "Category": "Blood Clotting Factors"
                    })
    
    def _process_special_programs_section(self, doc) -> None:
        """Process the special programs section of the PDF."""
        self.logger.info("Processing special programs section...")
        
        # Special programs section typically starts around page 31
        special_pages = range(30, len(doc))  # 0-indexed
        
        program_mappings = {
            "BRCA": "Breast and ovarian cancer susceptibility screening",
            "Cataract": "Cataract surgery",
            "Chiropractic": "Chiropractic precertification",
            "Diagnostic cardiology": "Diagnostic cardiology procedures",
            "Hip and knee": "Hip and knee arthroplasties",
            "Home health": "Home health care",
            "Infertility": "Infertility program",
            "Pain management": "Pain management procedures",
            "Radiology": "Radiology imaging",
            "Radiation oncology": "Radiation oncology"
        }
        
        for page_num in special_pages:
            if page_num >= len(doc):
                continue
                
            page = doc[page_num]
            text = page.get_text()
            lines = text.split('\n')
            
            current_program = ""
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Check if this line contains a program name
                for key, full_name in program_mappings.items():
                    if key.lower() in line.lower() and len(line) < 100:
                        current_program = full_name
                        break
                
                # Extract CPT codes from the line
                if current_program:
                    codes = re.findall(r'\b(\d{5})\b', line)
                    for code in codes:
                        self.categories["special_programs"].append({
                            "CPT/HCPCS Code": code,
                            "Program Name": current_program,
                            "Description": current_program,
                            "Precertification Required": "Yes",
                            "Category": "Special Programs"
                        })
    
    def _generate_excel_outputs(self, metadata: Dict) -> List[str]:
        """Generate Excel outputs for each category and a combined file."""
        self.logger.info("Generating Excel outputs...")
        
        # Create timestamp for filenames
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create a combined DataFrame
        all_data = []
        for category, items in self.categories.items():
            all_data.extend(items)
        
        if not all_data:
            self.logger.warning("No data extracted from PDF")
            return []
        
        # Create combined Excel with all data
        combined_file = os.path.join(self.output_dir, f"aetna_precert_complete_{timestamp}.xlsx")
        simplified_file = os.path.join(self.output_dir, f"aetna_precert_simplified_{timestamp}.xlsx")
        
        # Create Excel writer with multiple sheets
        with pd.ExcelWriter(combined_file, engine='xlsxwriter') as writer:
            # Add metadata sheet
            metadata_df = pd.DataFrame([metadata]).T.reset_index()
            metadata_df.columns = ["Property", "Value"]
            metadata_df.to_excel(writer, sheet_name="Metadata", index=False)
            
            # Add data sheets for each category
            for category_name, items in self.categories.items():
                if items:
                    df = pd.DataFrame(items)
                    sheet_name = category_name.replace("_", " ").title()
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Add combined data sheet
            combined_df = pd.DataFrame(all_data)
            combined_df.to_excel(writer, sheet_name="All Data", index=False)
            
            # Apply formatting
            self._format_excel_sheets(writer)
        
        # Create simplified version
        simplified_columns = ["CPT/HCPCS Code", "Description", "Precertification Required", "Category"]
        available_columns = [col for col in simplified_columns if col in combined_df.columns]
        simplified_df = combined_df[available_columns].drop_duplicates().sort_values("CPT/HCPCS Code")
        
        with pd.ExcelWriter(simplified_file, engine='xlsxwriter') as writer:
            simplified_df.to_excel(writer, sheet_name="Precertification List", index=False)
            self._format_excel_sheets(writer)
        
        self.logger.info("Excel files created:")
        self.logger.info(f"   - Complete: {combined_file}")
        self.logger.info(f"   - Simplified: {simplified_file}")
        
        return [combined_file, simplified_file]
    
    def _format_excel_sheets(self, writer) -> None:
        """Apply formatting to Excel sheets."""
        workbook = writer.book
        
        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'text_wrap': True,
            'valign': 'top',
            'fg_color': '#D7E4BC',
            'border': 1
        })
        
        cell_format = workbook.add_format({
            'text_wrap': True,
            'valign': 'top',
            'border': 1
        })
        
        # Apply formatting to each worksheet
        for sheet_name in writer.sheets:
            worksheet = writer.sheets[sheet_name]
            
            # Set column widths and apply formatting
            for col_num in range(10):  # Assume max 10 columns
                worksheet.set_column(col_num, col_num, 20, cell_format)
            
            # Format header row
            for col_num in range(10):
                worksheet.write(0, col_num, "", header_format)
    
    def _print_summary(self) -> None:
        """Print a summary of the processing results."""
        total_codes = sum(len(items) for items in self.categories.values())
        
        print("\n" + "="*60)
        print("PROCESSING COMPLETE!")
        print("="*60)
        print(f"Total codes extracted: {total_codes}")
        print(f"Service codes: {len(self.categories['services'])}")
        print(f"Drug codes: {len(self.categories['drugs'])}")
        print(f"Blood clotting factors: {len(self.categories['blood_clotting'])}")
        print(f"Special programs: {len(self.categories['special_programs'])}")
        print(f"Output directory: {self.output_dir}")
        print("="*60)
    
    def process_csv_codes(self, csv_file_path: str = "AETNACPTCODES.csv", excel_database_path: str = None) -> bool:
        """
        Read the existing AETNACPTCODES.csv file, match CPT codes against the Excel database,
        and populate the 'Precertification required or not required' column.
        """
        self.logger.info(f"Processing existing CSV file: {csv_file_path}")
        
        # Find the Excel database file if not provided
        if not excel_database_path:
            excel_database_path = self._find_latest_excel_database()
            if not excel_database_path:
                self.logger.error("No Excel database found. Please process PDF first.")
                return False
    
        try:
            # Check if AETNACPTCODES.csv exists
            if not os.path.exists(csv_file_path):
                self.logger.error(f"CSV file not found: {csv_file_path}")
                self.logger.info("Please make sure AETNACPTCODES.csv exists in the current directory")
                return False
        
            # Read the existing AETNACPTCODES.csv file
            try:
                input_df = pd.read_csv(csv_file_path)
            except:
                # Try with different encoding
                input_df = pd.read_csv(csv_file_path, encoding='latin-1')
        
            self.logger.info(f"Found {len(input_df)} CPT codes in {csv_file_path}")
        
            # Try to read from both simplified and complete Excel files
            database_df = None
            excel_files_to_try = []
            
            # Add the specified file first
            if excel_database_path:
                excel_files_to_try.append(excel_database_path)
            
            # Add other potential files
            simplified_files = glob.glob(os.path.join(self.output_dir, "*simplified*.xlsx"))
            complete_files = glob.glob(os.path.join(self.output_dir, "*complete*.xlsx"))
            excel_files_to_try.extend(simplified_files + complete_files)
            
            for excel_file in excel_files_to_try:
                try:
                    self.logger.info(f"Trying to read Excel file: {excel_file}")
                    
                    # Get list of sheets
                    excel_sheets = pd.ExcelFile(excel_file).sheet_names
                    self.logger.info(f"Available sheets: {excel_sheets}")
                    
                    # Try different sheets in order of preference
                    sheets_to_try = ["Precertification List", "All Data", "Services", "Special Programs"]
                    
                    for sheet_name in sheets_to_try:
                        if sheet_name in excel_sheets:
                            try:
                                database_df = pd.read_excel(excel_file, sheet_name=sheet_name)
                                self.logger.info(f"Successfully read from sheet: {sheet_name}")
                                self.logger.info(f"Database has {len(database_df)} rows")
                                break
                            except Exception as e:
                                self.logger.warning(f"Failed to read sheet {sheet_name}: {e}")
                                continue
                    
                    if database_df is not None:
                        break
                        
                except Exception as e:
                    self.logger.warning(f"Failed to read Excel file {excel_file}: {e}")
                    continue
            
            if database_df is None:
                self.logger.error("Could not read any Excel database file")
                return False
            
            # Debug: Show first few rows of database
            self.logger.info("First 10 rows of database:")
            print("\nDATABASE SAMPLE:")
            print(database_df.head(10).to_string())
            
            # Create a lookup dictionary from the database
            code_lookup = {}
            
            # Find the correct column names
            code_column = None
            precert_column = None
            
            for col in database_df.columns:
                if 'cpt' in col.lower() or 'code' in col.lower():
                    code_column = col
                    break
            
            for col in database_df.columns:
                if 'precert' in col.lower() or 'required' in col.lower():
                    precert_column = col
                    break
            
            if not code_column:
                code_column = database_df.columns[0]  # Use first column
            if not precert_column:
                precert_column = database_df.columns[2] if len(database_df.columns) > 2 else database_df.columns[1]
            
            self.logger.info(f"Using database columns - Code: '{code_column}', Precert: '{precert_column}'")
            
            # Build lookup dictionary
            for _, row in database_df.iterrows():
                code = row.get(code_column, '')
                if pd.isna(code):
                    continue
                    
                # Convert to string and clean
                code_str = str(code).strip()
                if code_str.endswith('.0'):
                    code_str = code_str[:-2]
                
                if code_str and code_str != 'nan':
                    precert_value = row.get(precert_column, 'Unknown')
                    code_lookup[code_str] = {
                        'Precertification Required': precert_value,
                        'Description': row.get('Description', ''),
                        'Category': row.get('Category', ''),
                        'Notes': row.get('Notes', '')
                    }
            
            self.logger.info(f"Built lookup dictionary with {len(code_lookup)} codes")
            
            # Debug: Show some codes from lookup
            sample_codes = list(code_lookup.keys())[:10]
            self.logger.info(f"Sample codes in lookup: {sample_codes}")
            
            # Find the CPT code column in the CSV
            cpt_column = None
            precert_column_csv = None
        
            for col in input_df.columns:
                if 'cpt' in col.lower() and 'code' in col.lower():
                    cpt_column = col
                elif 'precert' in col.lower() or ('required' in col.lower() and 'not' in col.lower()):
                    precert_column_csv = col
        
            # If columns not found by name, use positional
            if not cpt_column:
                cpt_column = input_df.columns[0]  # First column should be CPT Code
                self.logger.warning(f"Using first column as CPT codes: {cpt_column}")
        
            if not precert_column_csv:
                if len(input_df.columns) > 1:
                    precert_column_csv = input_df.columns[1]  # Second column should be precert
                    self.logger.warning(f"Using second column for precert status: {precert_column_csv}")
                else:
                    # Add the column if it doesn't exist
                    precert_column_csv = "Precertification required or not required"
                    input_df[precert_column_csv] = ""
        
            self.logger.info(f"CSV columns - CPT Code: '{cpt_column}', Precert: '{precert_column_csv}'")
        
            # Match codes and populate the precertification column
            matched_count = 0
            not_found_codes = []

            for index, row in input_df.iterrows():
                original_code = row[cpt_column]
                
                # Handle different data types and clean the code
                if pd.isna(original_code):
                    code = ""
                else:
                    # Convert to string and remove .0 if it's a float
                    code = str(original_code).strip()
                    if code.endswith('.0'):
                        code = code[:-2]  # Remove .0 suffix
                
                self.logger.info(f"Looking for code: '{code}' (original: '{original_code}')")
                
                # Look up the code in the database
                if code in code_lookup:
                    matched_count += 1
                    precert_info = code_lookup[code]
                    input_df.at[index, precert_column_csv] = precert_info['Precertification Required']
                    self.logger.info(f"FOUND: {code} -> {precert_info['Precertification Required']}")
                else:
                    not_found_codes.append(code)
                    input_df.at[index, precert_column_csv] = 'NOT FOUND'
                    self.logger.warning(f"NOT FOUND: {code}")
                    
                    # Debug: Show similar codes
                    similar_codes = [k for k in code_lookup.keys() if code in k or k in code]
                    if similar_codes:
                        self.logger.info(f"Similar codes found: {similar_codes[:5]}")
        
            # Save the updated CSV file
            input_df.to_csv(csv_file_path, index=False)
        
            # Print summary
            print("\n" + "="*60)
            print("CSV PROCESSING COMPLETE!")
            print("="*60)
            print(f"Total CPT codes processed: {len(input_df)}")
            print(f"Codes matched in database: {matched_count}")
            print(f"Codes not found: {len(not_found_codes)}")
            print(f"Updated file: {csv_file_path}")
            print("="*60)
        
            # Show sample of updated data
            print(f"\nSample of updated {csv_file_path}:")
            print(input_df.head(10).to_string(index=False))
        
            if len(input_df) > 10:
                print(f"\n... and {len(input_df) - 10} more rows")
        
            # Show codes that weren't found
            if not_found_codes:
                print(f"\nCodes not found in database:")
                for code in not_found_codes[:10]:  # Show first 10
                    print(f"   - {code}")
                if len(not_found_codes) > 10:
                    print(f"   ... and {len(not_found_codes) - 10} more")
        
            self.logger.info(f"CSV processing completed. Updated file: {csv_file_path}")
            return True
        
        except Exception as e:
            self.logger.error(f"Error processing CSV: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def _find_latest_excel_database(self) -> Optional[str]:
        """Find the latest Excel database file in the output directory."""
        # Try simplified first, then complete
        patterns = ["*simplified*.xlsx", "*complete*.xlsx"]
        for pattern in patterns:
            files = glob.glob(os.path.join(self.output_dir, pattern))
            if files:
                return max(files, key=os.path.getmtime)
        return None


def find_latest_excel(directory: str, pattern: str = "*complete*.xlsx") -> Optional[str]:
    """Find the latest Excel file matching the pattern in the directory."""
    files = glob.glob(os.path.join(directory, pattern))
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def main():
    """Main function to run the processor with command line arguments."""
    # Set pandas display options to show all data
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    pd.set_option('display.expand_frame_repr', False)
    
    parser = argparse.ArgumentParser(
        description="Aetna Precertification List Processor with CSV Matching",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Run everything automatically (PDF processing + CSV update)
    python aetna_cpt_processor_production.py
    
    # Process specific PDF
    python aetna_cpt_processor_production.py --pdf 2025_Precert_List.pdf
    
    # Update specific CSV file
    python aetna_cpt_processor_production.py --update-csv --csv-file my_codes.csv
        """
    )
    
    parser.add_argument(
        "--pdf", "-p", 
        help="Path to the Aetna Precertification List PDF (auto-detected if not specified)"
    )
    
    parser.add_argument(
        "--update-csv", "-u",
        action="store_true",
        help="Update existing AETNACPTCODES.csv with precertification requirements"
    )
    
    parser.add_argument(
        "--csv-file", "-c",
        default="AETNACPTCODES.csv",
        help="Path to CSV file to update (default: AETNACPTCODES.csv)"
    )
    
    parser.add_argument(
        "--excel", "-e",
        help="Path to Excel database file (if not specified, will use latest)"
    )
    
    parser.add_argument(
        "--output", "-o", 
        default="output",
        help="Output directory for generated files (default: output)"
    )
    
    args = parser.parse_args()
    
    # AUTO-DETECT MODE: If no arguments provided, run everything automatically
    if not any([args.pdf, args.update_csv]):
        print("AUTO-DETECT MODE: Running complete processing...")
        print("="*60)
        
        # 1. Auto-detect PDF file
        pdf_file = None
        pdf_patterns = ["*.pdf", "2025_Precert_List.pdf", "*precert*.pdf", "*aetna*.pdf"]
        
        for pattern in pdf_patterns:
            pdf_files = glob.glob(pattern)
            if pdf_files:
                pdf_file = pdf_files[0]  # Use the first match
                break
        
        if not pdf_file:
            print("ERROR: No PDF file found. Please place your Aetna PDF in the current directory.")
            print("   Looking for files like: 2025_Precert_List.pdf, *precert*.pdf, *aetna*.pdf")
            return False
        
        # 2. Auto-detect CSV file
        csv_file = args.csv_file
        if not os.path.exists(csv_file):
            print(f"ERROR: CSV file '{csv_file}' not found in current directory.")
            print("   Please make sure AETNACPTCODES.csv exists.")
            return False
        
        print(f"Found PDF: {pdf_file}")
        print(f"Found CSV: {csv_file}")
        print("="*60)
        
        # Set the detected files
        args.pdf = pdf_file
        args.update_csv = True
    
    # Create processor
    processor = AetnaCompletePrecertProcessor(args.pdf or "dummy.pdf", args.output)
    
    success = True
    
    # Process PDF if specified
    if args.pdf:
        if not os.path.exists(args.pdf):
            print(f"ERROR: PDF file '{args.pdf}' not found!")
            return False
        
        print("Starting PDF processing...")
        print(f"PDF: {args.pdf}")
        print(f"Output: {args.output}")
        print("-" * 60)
        
        success = processor.process_pdf()
        
        if not success:
            print("ERROR: PDF processing failed. Check the log file for details.")
            return False
    
    # Update CSV if specified
    if args.update_csv:
        print("\nStarting CSV update...")
        print(f"CSV file: {args.csv_file}")
        if args.excel:
            print(f"Database: {args.excel}")
        print("-" * 60)
        
        csv_success = processor.process_csv_codes(args.csv_file, args.excel)
        success = success and csv_success
        
        if not csv_success:
            print("ERROR: CSV update failed. Check the log file for details.")
    
    if success:
        print(f"\nALL PROCESSING COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"Excel files saved to: {args.output}")
        if args.update_csv:
            print(f"Updated CSV file: {args.csv_file}")
        print("Your AETNACPTCODES.csv now has precertification requirements populated!")
        print("="*60)
    
    return success


if __name__ == "__main__":
    main()
