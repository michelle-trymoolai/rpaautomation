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
    and organizes them into structured Excel files with reporting capabilities.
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
        self.logger.info(f" Processing PDF: {self.pdf_path}")
        
        if not os.path.exists(self.pdf_path):
            self.logger.error(f" PDF file not found: {self.pdf_path}")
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
            
            self.logger.info(f" PDF has {len(doc)} pages")
            
            # Process each section of the PDF
            self._process_services_section(doc)
            self._process_drugs_section(doc)
            self._process_blood_clotting_section(doc)
            self._process_special_programs_section(doc)
            
            # Generate Excel outputs
            excel_files = self._generate_excel_outputs(metadata)
            
            # Generate HTML report
            self._generate_html_report(metadata, excel_files)
            
            self.logger.info(" PDF processing completed successfully")
            self._print_summary()
            
            doc.close()
            return True
            
        except Exception as e:
            self.logger.error(f" Error processing PDF: {str(e)}")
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
        self.logger.info("🔍 Processing services section...")
        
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
        self.logger.info(" Processing drugs section...")
        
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
        self.logger.info(" Processing blood clotting factors section...")
        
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
        self.logger.info(" Processing special programs section...")
        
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
        self.logger.info(" Generating Excel outputs...")
        
        # Create timestamp for filenames
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create a combined DataFrame
        all_data = []
        for category, items in self.categories.items():
            all_data.extend(items)
        
        if not all_data:
            self.logger.warning(" No data extracted from PDF")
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
        
        self.logger.info(f"📄 Excel files created:")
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
    
    def _generate_html_report(self, metadata: Dict, excel_files: List[str]) -> None:
        """Generate an HTML summary report."""
        self.logger.info("📋 Generating HTML report...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.output_dir, f"aetna_precert_report_{timestamp}.html")
        
        # Calculate statistics
        total_codes = sum(len(items) for items in self.categories.values())
        
        # Create HTML content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Aetna Precertification List Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
                h1, h2 {{ color: #005A9C; }}
                h1 {{ border-bottom: 3px solid #005A9C; padding-bottom: 10px; }}
                .summary {{ background-color: #f0f7ff; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                .stats {{ display: flex; flex-wrap: wrap; gap: 20px; margin: 20px 0; }}
                .stat-box {{ background: white; padding: 15px; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); min-width: 150px; }}
                .stat-number {{ font-size: 2em; font-weight: bold; color: #005A9C; }}
                .stat-label {{ color: #666; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #f2f2f2; font-weight: bold; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .files {{ background-color: #e8f5e8; padding: 15px; border-radius: 5px; margin: 20px 0; }}
                .timestamp {{ color: #666; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <h1> Aetna Precertification List Report</h1>
            
            <div class="summary">
                <h2>📋 Processing Summary</h2>
                <p><strong>PDF Version Date:</strong> {metadata.get('PDF Version Date', 'Unknown')}</p>
                <p><strong>Date Processed:</strong> {metadata.get('Date Processed', 'Unknown')}</p>
                <p><strong>PDF File:</strong> {metadata.get('PDF File', 'Unknown')}</p>
                <p><strong>Total Pages:</strong> {metadata.get('Total Pages', 'Unknown')}</p>
            </div>
            
            <div class="stats">
                <div class="stat-box">
                    <div class="stat-number">{total_codes}</div>
                    <div class="stat-label">Total Codes Extracted</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{len(self.categories['services'])}</div>
                    <div class="stat-label">Service Codes</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{len(self.categories['drugs'])}</div>
                    <div class="stat-label">Drug Codes</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{len(self.categories['blood_clotting'])}</div>
                    <div class="stat-label">Blood Clotting Factors</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number">{len(self.categories['special_programs'])}</div>
                    <div class="stat-label">Special Programs</div>
                </div>
            </div>
        """
        
        # Add category breakdowns
        for category_name, items in self.categories.items():
            if items:
                html_content += f"""
                <h2> {category_name.replace('_', ' ').title()}</h2>
                <table>
                    <tr><th>Code</th><th>Description</th><th>Precertification Required</th></tr>
                """
                
                # Show first 10 items as examples
                for item in items[:10]:
                    code = item.get('CPT/HCPCS Code', '')
                    desc = item.get('Description', item.get('Drug Name', ''))[:100]
                    precert = item.get('Precertification Required', 'Yes')
                    html_content += f"<tr><td>{code}</td><td>{desc}...</td><td>{precert}</td></tr>"
                
                if len(items) > 10:
                    html_content += f"<tr><td colspan='3'><em>... and {len(items) - 10} more items</em></td></tr>"
                
                html_content += "</table>"
        
        # Add file information
        html_content += f"""
            <div class="files">
                <h2>📁 Generated Files</h2>
                <ul>
        """
        
        for file_path in excel_files:
            filename = os.path.basename(file_path)
            html_content += f"<li>{filename}</li>"
        
        html_content += f"""
                </ul>
            </div>
            
            <div class="timestamp">
                Report generated on {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}
            </div>
        </body>
        </html>
        """
        
        # Write HTML file
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        self.logger.info(f"📋 HTML report created: {report_file}")
    
    def _print_summary(self) -> None:
        """Print a summary of the processing results."""
        total_codes = sum(len(items) for items in self.categories.values())
        
        print("\n" + "="*60)
        print(" PROCESSING COMPLETE!")
        print("="*60)
        print(f" Total codes extracted: {total_codes}")
        print(f" Service codes: {len(self.categories['services'])}")
        print(f"Drug codes: {len(self.categories['drugs'])}")
        print(f" Blood clotting factors: {len(self.categories['blood_clotting'])}")
        print(f" Special programs: {len(self.categories['special_programs'])}")
        print(f" Output directory: {self.output_dir}")
        print("="*60)
    
    def extract_specific_codes(self, codes: List[str] = None, category: str = None) -> pd.DataFrame:
        """Extract specific codes or categories from the processed data."""
        # Create combined DataFrame
        all_data = []
        for items in self.categories.values():
            all_data.extend(items)
        
        if not all_data:
            return pd.DataFrame()
        
        df = pd.DataFrame(all_data)
        
        # Filter by codes if provided
        if codes:
            df = df[df["CPT/HCPCS Code"].isin(codes)]
        
        # Filter by category if provided
        if category:
            df = df[df["Category"].str.contains(category, case=False, na=False)]
        
        return df


def main():
    """Main function to run the processor with command line arguments."""
    parser = argparse.ArgumentParser(
        description="Complete Aetna Precertification List Processor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Basic usage
    python aetna_complete_processor.py
    
    # Specify custom PDF and output directory
    python aetna_complete_processor.py --pdf my_aetna_list.pdf --output my_output
    
    # Extract specific codes after processing
    python aetna_complete_processor.py --extract-codes J0585 J0586 J0587
    
    # Extract specific category
    python aetna_complete_processor.py --extract-category "Drugs"
        """
    )
    
    parser.add_argument(
        "--pdf", "-p", 
        default="2025_Precert_List.pdf",
        help="Path to the Aetna Precertification List PDF (default: 2025_Precert_List.pdf)"
    )
    
    parser.add_argument(
        "--output", "-o", 
        default="output",
        help="Output directory for generated files (default: output)"
    )
    
    parser.add_argument(
        "--extract-codes", "-c",
        nargs="+",
        help="Extract specific CPT/HCPCS codes after processing"
    )
    
    parser.add_argument(
        "--extract-category", "-t",
        help="Extract specific category (Services, Drugs, etc.) after processing"
    )
    
    args = parser.parse_args()
    
    # Check if PDF exists
    if not os.path.exists(args.pdf):
        print(f" Error: PDF file '{args.pdf}' not found!")
        print("Please make sure the PDF file exists or specify the correct path with --pdf")
        return False
    
    # Create and run the processor
    print(" Starting Aetna Precertification List Processor...")
    print(f" PDF: {args.pdf}")
    print(f" Output: {args.output}")
    print("-" * 60)
    
    processor = AetnaCompletePrecertProcessor(args.pdf, args.output)
    success = processor.process_pdf()
    
    if success:
        # Handle extraction requests
        if args.extract_codes or args.extract_category:
            print("\n🔍 Extracting specific data...")
            extracted_df = processor.extract_specific_codes(args.extract_codes, args.extract_category)
            
            if not extracted_df.empty:
                print(f"Found {len(extracted_df)} matching entries:")
                print(extracted_df.to_string(index=False))
                
                # Save extracted data
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                extract_file = os.path.join(args.output, f"extracted_data_{timestamp}.xlsx")
                extracted_df.to_excel(extract_file, index=False)
                print(f" Extracted data saved to: {extract_file}")
            else:
                print(" No matching data found.")
        
        print(f"\n All files saved to: {args.output}")
        return True
    else:
        print(" Processing failed. Check the log file for details.")
        return False


if __name__ == "__main__":
    main()
