import pandas as pd
import numpy as np
from collections import defaultdict
import time
import json

class DetailedNPIPracticeAnalyzer:
    def __init__(self, filepath, chunk_size=50000, min_practice_size=20):
        self.filepath = filepath
        self.chunk_size = chunk_size
        self.min_practice_size = min_practice_size
        
        # Behavioral health taxonomy codes
        self.bh_taxonomy_codes = [
            '207R00000X', '207RC0000X', '207RH0003X',  
            '1041C0700X', '101Y00000X', '163W00000X', 
            '231H00000X', '363L00000X', '363A00000X'
        ]
        
        # Results tracker
        self.results = {
            'total_processed': 0,
            'large_practices_by_state': defaultdict(list),
            'state_npi_tracking': defaultdict(set)
        }
        
        # Column mapping
        self.column_map = {
            'npi': None,
            'organization_name': None,
            'state': None,
            'city': None,
            'taxonomy_1': None,
            'parent_org': None
        }

    def identify_columns(self, chunk):
        """
        Dynamically identify relevant columns
        """
        columns = chunk.columns.tolist()
        
        # Potential column name variations
        npi_variations = ['NPI', 'National Provider Identifier']
        org_name_variations = [
            'Provider Organization Name (Legal Business Name)', 
            'Organization Name', 
            'Business Name'
        ]
        state_variations = [
            'Provider Business Mailing Address State Name', 
            'State', 
            'Provider State'
        ]
        city_variations = [
            'Provider Business Mailing Address City Name', 
            'City', 
            'Provider City'
        ]
        taxonomy_variations = [
            'Healthcare Provider Taxonomy Code_1', 
            'Primary Taxonomy Code'
        ]
        parent_org_variations = [
            'Parent Organization LBN', 
            'Parent Organization', 
            'Organization Parent'
        ]
        
        # Helper function to find column
        def find_column(variations):
            for var in variations:
                if var in columns:
                    return var
            return None
        
        # Populate column map
        self.column_map['npi'] = find_column(npi_variations)
        self.column_map['organization_name'] = find_column(org_name_variations)
        self.column_map['state'] = find_column(state_variations)
        self.column_map['city'] = find_column(city_variations)
        self.column_map['taxonomy_1'] = find_column(taxonomy_variations)
        self.column_map['parent_org'] = find_column(parent_org_variations)
        
        # Verify critical columns
        critical_columns = ['npi', 'state', 'taxonomy_1']
        for col, value in self.column_map.items():
            if col in critical_columns and value is None:
                raise ValueError(f"Could not find critical column: {col}")

    def process_chunk(self, chunk):
        """
        Process a chunk of NPI data
        """
        # Identify columns on first chunk
        if self.column_map['npi'] is None:
            self.identify_columns(chunk)
        
        # Convert to string and clean
        chunk = chunk.astype(str).apply(lambda x: x.str.strip())
        
        # Update total processed
        self.results['total_processed'] += len(chunk)
        
        # Filter behavioral health providers
        bh_providers = chunk[
            chunk[self.column_map['taxonomy_1']].isin(self.bh_taxonomy_codes)
        ].copy()
        
        # Identify large practices by state
        practice_groups = bh_providers.groupby([
            self.column_map['city'], 
            self.column_map['state'],
            self.column_map['parent_org']
        ]).size()
        
        # Find large practices (20+ practitioners)
        large_practices = practice_groups[practice_groups >= self.min_practice_size]
        
        # Collect detailed information for large practices
        for (city, state, org), size in large_practices.items():
            # Find providers in this large practice
            practice_providers = bh_providers[
                (bh_providers[self.column_map['city']] == city) &
                (bh_providers[self.column_map['state']] == state) &
                (bh_providers[self.column_map['parent_org']] == org)
            ]
            
            # Collect practice details
            practice_detail = {
                'state': state,
                'city': city,
                'parent_organization': org,
                'practice_size': size,
                'npis': practice_providers[self.column_map['npi']].unique().tolist()
            }
            
            # Track large practices
            self.results['large_practices_by_state'][state].append(practice_detail)
            
            # Track first few NPIs for each state
            self.results['state_npi_tracking'][state].update(
                practice_providers[self.column_map['npi']].unique()[:5]
            )
        
        # Print interim report
        self.print_interim_report()

    def print_interim_report(self):
        """
        Print incremental tracking of NPIs by state
        """
        print("\n===== Interim NPI Tracking =====")
        for state, npis in self.results['state_npi_tracking'].items():
            print(f"{state}: First few NPIs = {list(npis)}")

    def analyze(self):
        """
        Analyze the entire NPI dataset
        """
        start_time = time.time()
        
        # Use chunked reading to manage memory
        chunk_reader = pd.read_csv(
            self.filepath, 
            chunksize=self.chunk_size, 
            low_memory=False
        )
        
        for chunk_num, chunk in enumerate(chunk_reader, 1):
            print(f"\n--- Processing Chunk {chunk_num} ---")
            self.process_chunk(chunk)
        
        print(f"\nTotal Analysis Time: {time.time() - start_time:.2f} seconds")
        return self.results

    def save_final_report(self, output_file='npi_practice_analysis.json'):
        """
        Save comprehensive report to JSON 
        """
        def convert_to_serializable(obj):
            if isinstance(obj, (np.integer, np.floating, set)):
                return list(obj) if isinstance(obj, set) else float(obj)
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_to_serializable(v) for v in obj]
            return obj
        
        serializable_report = convert_to_serializable(self.results)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_report, f, indent=2, ensure_ascii=False)
        
        print(f"\nFinal report saved to {output_file}")
        return output_file

    def print_key_insights(self):
        """
        Print key market intelligence insights
        """
        print("\n===== NPI Practice Market Intelligence =====")
        
        # Sort states by number of large practices
        sorted_states = sorted(
            self.results['large_practices_by_state'].items(), 
            key=lambda x: len(x[1]), 
            reverse=True
        )
        
        print("\nState | Total Large Practices | Sample NPIs")
        print("-" * 50)
        for state, practices in sorted_states:
            print(f"{state:<5} | {len(practices):<20} | {list(self.results['state_npi_tracking'][state])[:5]}")

def main(filepath):
    # Initialize analyzer
    analyzer = DetailedNPIPracticeAnalyzer(filepath, chunk_size=50000)
    
    # Run analysis
    analyzer.analyze()
    
    # Save final report
    analyzer.save_final_report()
    
    # Print key insights
    analyzer.print_key_insights()

if __name__ == '__main__':
    filepath = 'npidata_pfile_20050523-20251207.csv'
    main(filepath)