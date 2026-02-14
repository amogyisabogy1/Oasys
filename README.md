Replace npidata_pfile_20050523-20251207.csv with the name of your NPI file

In the script, a "large practice" is defined by this specific line:

large_practices = practice_groups[practice_groups >= self.min_practice_size]
Where self.min_practice_size is set to 20 in the initialization:
pythondef __init__(self, filepath, chunk_size=50000, min_practice_size=20):
    # ...
    self.min_practice_size = min_practice_size

The grouping is done using these columns:
pythonpractice_groups = bh_providers.groupby([
    self.column_map['city'], 
    self.column_map['state'],
    self.column_map['parent_org']
]).size()

This means a "large practice" is defined as:

A group of providers in the same city
In the same state
Under the same parent organization
With 20 or more practitioners


