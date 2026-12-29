select unnest(features) as feature, filename
from read_json('data/census/*.geojson', filename = true, format = 'unstructured', records = true, columns = {features: 'JSON[]'}, maximum_object_size = 200000000)
