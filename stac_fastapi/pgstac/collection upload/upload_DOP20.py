import pystac
from datetime import datetime, timezone
import requests
import os
import re
from shapely.geometry import box, mapping
from pyproj import CRS, Transformer
from tqdm import tqdm
import json

# --- Configuration ---
STAC_API_URL = "http://localhost:8082"
DOP20_DATA_DIR = "/Volumes/Paul Adata/DOP20" # User provided path
CRS_UTM32_EPSG = 25832
CRS_WGS84_EPSG = 4326

TODAYS_DATE_UTC = datetime.now(timezone.utc)
COLLECTION_TEMPORAL_START = datetime(TODAYS_DATE_UTC.year, 1, 1, tzinfo=timezone.utc)
COLLECTION_TEMPORAL_END = datetime(TODAYS_DATE_UTC.year, 12, 31, tzinfo=timezone.utc)

transformer = Transformer.from_crs(CRS_UTM32_EPSG, CRS_WGS84_EPSG, always_xy=True)

def extract_bbox_from_filename(filename: str) -> tuple[list[float], list[float]]:
    match = re.match(r"E(\d+)N(\d+)_1km_dop20\.jpg", filename)
    if not match:
        raise ValueError(f"Filename does not match expected pattern: {filename}")

    e_km_val = int(match.group(1))
    n_km_val = int(match.group(2))

    min_x_utm = float(e_km_val * 1000)
    max_x_utm = float((e_km_val + 1) * 1000)
    min_y_utm = float((n_km_val - 1) * 1000)
    max_y_utm = float(n_km_val * 1000)

    proj_bbox = [min_x_utm, min_y_utm, max_x_utm, max_y_utm]

    lon_min, lat_min, lon_max, lat_max = transformer.transform_bounds(
        left=min_x_utm, bottom=min_y_utm, right=max_x_utm, top=max_y_utm
    )
    
    bbox_wgs84 = [lon_min, lat_min, lon_max, lat_max]
    return proj_bbox, bbox_wgs84

def create_and_post_dop20_collection():
    # ... (This function remains unchanged)
    collection_id = "dop20-germany"
    germany_utm_bbox = [0.0, 5200000.0, 1000000.0, 6200000.0]
    germany_lon_min, germany_lat_min, germany_lon_max, germany_lat_max = transformer.transform_bounds(
        left=germany_utm_bbox[0], bottom=germany_utm_bbox[1], right=germany_utm_bbox[2], top=germany_utm_bbox[3]
    )
    germany_wgs84_bbox = [germany_lon_min, germany_lat_min, germany_lon_max, germany_lat_max]
    spatial_extent = pystac.SpatialExtent([germany_wgs84_bbox])
    temporal_extent = pystac.TemporalExtent([[COLLECTION_TEMPORAL_START, COLLECTION_TEMPORAL_END]])
    extent = pystac.Extent(spatial_extent, temporal_extent)
    dop20_collection = pystac.Collection(
        id=collection_id,
        description=f"Digital Orthophotos 20cm (DOP20) for Germany, provided as 1x1km tiles. Dates set to {TODAYS_DATE_UTC.year}.",
        title="DOP20 Orthoimages Germany (1x1km Tiles)",
        license="OGD-Nutzungsbedingungen_Geobasisdaten_2_0 (Germany)",
        extent=extent,
        keywords=["orthoimage", "germany", "dop20", "imagery", "1km-tile", "utm32"],
        providers=[pystac.Provider(name="German State Surveying Agencies (AdV)", roles=[pystac.ProviderRole.PRODUCER, pystac.ProviderRole.PROCESSOR], url="https://www.adv-online.de/")],
        extra_fields={"stac_extensions": ["https://stac-extensions.github.io/projection/v1.0.0/schema.json"], "proj:epsg": CRS_UTM32_EPSG}
    )
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(f"{STAC_API_URL}/collections", headers=headers, data=json.dumps(dop20_collection.to_dict()))
        response.raise_for_status()
        print(f"Collection '{collection_id}' created successfully: {response.json()}")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 409:
            print(f"Collection '{collection_id}' already exists. Skipping creation.")
        else:
            print(f"Error creating collection '{collection_id}': {e}"); print(f"Response: {e.response.text}")
    except Exception as e:
        print(f"An unexpected error occurred during collection creation: {e}")
    return collection_id

def create_and_post_dop20_items(collection_id):
    if not os.path.exists(DOP20_DATA_DIR):
        print(f"Error: DOP20 data directory not found at {DOP20_DATA_DIR}"); return
    jpg_files = [f for f in os.listdir(DOP20_DATA_DIR) if f.endswith(".jpg") and re.match(r"E\d+N\d+_1km_dop20\.jpg", f)]
    if not jpg_files:
        print(f"No DOP20 JPG files found in {DOP20_DATA_DIR}."); return
    print(f"Found {len(jpg_files)} DOP20 JPG files to process.")

    for file_name in tqdm(jpg_files, desc=f"Uploading items to {collection_id}"):
        item_id = file_name.replace(".jpg", "")
        file_path = os.path.join(DOP20_DATA_DIR, file_name)

        try:
            proj_bbox, wgs84_bbox = extract_bbox_from_filename(file_name)
            item_datetime = TODAYS_DATE_UTC
            
            item = pystac.Item(
                id=item_id, datetime=item_datetime, geometry=mapping(box(*wgs84_bbox)),
                bbox=wgs84_bbox,
                properties={"proj:epsg": CRS_UTM32_EPSG, "proj:bbox": proj_bbox, "gsd": 0.20},
                collection=collection_id
            )

            # Asset 1: The main image data
            item.add_asset(
                key="data",
                asset=pystac.Asset(
                    href=f"file://{file_path}",
                    media_type=pystac.MediaType.JPEG, # This constant usually exists, but 'image/jpeg' would also work
                    title=f"DOP20 Orthoimage Tile {item_id}",
                    roles=["data", "visual"]
                )
            )

            # >>>>>>>>>> CORRECTED LINE HERE <<<<<<<<<<
            # Asset 2: The world file for georeferencing
            world_file_path = os.path.splitext(file_path)[0] + ".jgw"
            item.add_asset(
                key="world_file",
                asset=pystac.Asset(
                    href=f"file://{world_file_path}",
                    media_type='text/plain', # Use the raw string instead of the constant
                    title="JGW World File",
                    roles=["metadata", "georeferencing"]
                )
            )
            # >>>>>>>>>> END OF CHANGE <<<<<<<<<<
            
            headers = {"Content-Type": "application/json"}
            response = requests.post(f"{STAC_API_URL}/collections/{collection_id}/items", headers=headers, data=json.dumps(item.to_dict()))
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 409:
                pass
            else:
                print(f"Error creating item '{item_id}': {e}"); print(f"Response: {e.response.text}")
        except ValueError as e:
            print(f"Skipping file {file_name} due to metadata extraction error: {e}")
        except Exception as e:
            print(f"An unexpected error occurred for item '{item_id}': {e}")

if __name__ == "__main__":
    dop20_collection_id = create_and_post_dop20_collection()
    if dop20_collection_id:
        create_and_post_dop20_items(dop20_collection_id)
    print("\n--- Verification Links ---")
    print(f"Browse all collections: {STAC_API_URL}/collections")
    print(f"Browse DOP20 collection: {STAC_API_URL}/collections/dop20-germany")
    print(f"Search for items in DOP20 collection: {STAC_API_URL}/search?collections=dop20-germany")