import os
import re
from tqdm import tqdm

# --- Configuration ---
# This MUST match the directory where your JPGs are stored
DOP20_DATA_DIR = "/Volumes/Paul Adata/DOP20"

# These values MUST match your downloaded data
TILE_SIZE_METERS = 1000.0
IMAGE_WIDTH_PIXELS = 2048.0
IMAGE_HEIGHT_PIXELS = 2048.0


def create_world_files():
    """
    Iterates through the DOP20 directory and creates a .jgw world file
    for each .jpg file found.
    """
    if not os.path.exists(DOP20_DATA_DIR):
        print(f"Error: Directory not found at {DOP20_DATA_DIR}")
        return

    jpg_files = [f for f in os.listdir(DOP20_DATA_DIR) if f.endswith(".jpg")]
    if not jpg_files:
        print(f"No JPG files found in {DOP20_DATA_DIR}.")
        return

    print(f"Found {len(jpg_files)} JPG files. Generating world files...")

    # Calculate pixel size (resolution)
    pixel_size_x = TILE_SIZE_METERS / IMAGE_WIDTH_PIXELS
    pixel_size_y = -TILE_SIZE_METERS / IMAGE_HEIGHT_PIXELS # Must be negative

    for jpg_filename in tqdm(jpg_files, desc="Creating .jgw files"):
        match = re.match(r"E(\d+)N(\d+)_1km_dop20\.jpg", jpg_filename)
        if not match:
            print(f"Skipping file with unexpected name: {jpg_filename}")
            continue
        
        # Calculate the coordinates of the top-left EDGE of the tile
        e_km_val = int(match.group(1))
        n_km_val = int(match.group(2))
        top_left_x_edge = float(e_km_val * 1000)
        top_left_y_edge = float(n_km_val * 1000)

        # World file requires the coordinate of the CENTER of the top-left pixel
        top_left_x_center = top_left_x_edge + (pixel_size_x / 2.0)
        top_left_y_center = top_left_y_edge + (pixel_size_y / 2.0) # Add the negative pixel size

        # Define the 6 lines for the world file
        world_file_content = (
            f"{pixel_size_x}\n"
            "0.0\n"
            "0.0\n"
            f"{pixel_size_y}\n"
            f"{top_left_x_center}\n"
            f"{top_left_y_center}\n"
        )
        
        # Write the content to the .jgw file
        jgw_filename = os.path.splitext(jpg_filename)[0] + ".jgw"
        jgw_filepath = os.path.join(DOP20_DATA_DIR, jgw_filename)
        
        with open(jgw_filepath, "w") as f:
            f.write(world_file_content)

if __name__ == "__main__":
    create_world_files()
    print("\nWorld file generation complete!")
    print("You can now add the JPG layers to QGIS, and they should appear in the correct location.")