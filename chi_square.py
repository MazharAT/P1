'''her vil chi squard attack blive skrevet i kode, for at tjekke p-værdien
Chi-square steganalysis for 8-bit LSB replacement images.
vigtig påmindelse:
p-value er en upper-tail goodness-of-fit værdi for
pair-equalisation model, ikke en fuldt ud sandsynlighed for embedding er lavet på billedet
- Høj p-værdi: Histogrammet er foreneligt med LSB replacement-modellen.
- Lav p-værdi: Histogrammet afviger kraftigt fra det forventede mønster ved LSB replacement.
'''

from pathlib import Path
#NumPy er et bibliotek til matematiske beregninger og håndtering af arrays.
import numpy as np
#PIL (Pillow) er et bibliotek til at åbne og behandle billeder.
from PIL import Image
#SciPy er et bibliotek til videnskabelige og statistiske beregninger.
from scipy.stats import chi2

def chi_square_p_value(image: np.ndarray) -> tuple[float, float, int]:
    #Return (chi-square statistic, p-value, degrees of freedom).
    if image.ndim == 2:
        #greyscale image, flatten to 1D array
        values = image.ravel()
    elif image.ndim == 3 and image.shape[2] >= 3:
        #RGB image, flatten to 1D array of channel values
        values = image[:, :, :3].reshape(-1)
    else:
        raise ValueError("Image must be grayscale or RGB/RGBA.")
    #grupper pixelværdierne i et histogram for at kunne beregne chi-square statistikken
    histogram = np.bincount(values.astype(np.uint8), minlength=256)
    statistic = 0.0
    valid_pairs = 0

    for even_value in range(0, 256, 2):
        #udregner chi-square statistikken for hver par af pixelværdier (0,1), (2,3), ..., (254,255)
        even_count = int(histogram[even_value])
        odd_count = int(histogram[even_value + 1])
        expected = (even_count + odd_count) / 2.0

        #Reporten eksludere pairs med forventet frequency <= 4.
        if expected > 4:
            statistic += (even_count - expected) ** 2 / expected
            valid_pairs += 1

    # Beregner antal frihedsgrader ud fra antallet af gyldige par
    degrees_of_freedom = valid_pairs - 1

    # Hvis der ikke er nok gyldige par, kan vi ikke beregne en p-værdi
    if degrees_of_freedom <= 0:
        return statistic, float("nan"), 0

    # Beregner p-værdien ud fra chi-square-statistikken og frihedsgraderne
    p_value = float(chi2.sf(statistic, degrees_of_freedom))

    # Returnerer chi-square-værdien, p-værdien og antal frihedsgrader
    return statistic, p_value, degrees_of_freedom

def choose_grid(width: int, height: int) -> tuple[int, int]:

    # Beregner det samlede antal pixels i billedet
    pixel_count = width * height

    # Finder den korteste side af billedet
    shortest_side = min(width, height)

    # Hvis billedet er stort nok, opdeles det i 3 x 3 felter (9 blocks)
    if pixel_count >= 500_000 and shortest_side >= 90:
        return 3, 3

    # Hvis billedet er mellemstort, opdeles det i 2 x 4 eller 4 x 2 felter (8 blocks)
    # Det afhænger af, om billedet er bredere eller højere
    if pixel_count >= 100_000 and shortest_side >= 45:
        return (2, 4) if width >= height else (4, 2)

    # Hvis ingen af kravene ovenfor er opfyldt, opdeles billedet i 2 x 2 felter (4 blocks)
    return 2, 2

def split_into_blocks(image: np.ndarray, rows: int, columns: int) -> list[dict]:
    # Splitter billedet op i mindre blokke baseret på det ønskede antal rækker og kolonner
    height, width = image.shape[:2]
    y_edges = np.linspace(0, height, rows + 1, dtype=int)
    x_edges = np.linspace(0, width, columns + 1, dtype=int)
    blocks = []

    for row in range(rows):
        for column in range(columns):
            x0, x1 = int(x_edges[column]), int(x_edges[column + 1])
            y0, y1 = int(y_edges[row]), int(y_edges[row + 1])
            blocks.append({
                "row": row + 1,
                "column": column + 1,
                "bounds": (x0, y0, x1, y1),
                "image": image[y0:y1, x0:x1],
            })
    return blocks

def analyse_image(image_path: str) -> dict:
    # Læs billedet fra den angivne sti og konverter det til et NumPy-array på RBG-format
    image = np.asarray(Image.open(image_path).convert("RGB"))
    #forventer 2 værdier, height og width, som er billedets dimensioner
    height, width = image.shape[:2]
    # Beregner chi-square statistikken, p-værdien og frihedsgraderne for hele billedet
    full_statistic, full_p, full_df = chi_square_p_value(image)

    rows, columns = choose_grid(width, height)
    # Splitter billedet op i blokke baseret på det valgte gitter
    block_results = []
    # For hver blok beregnes chi-square statistikken, p-værdien og frihedsgraderne
    for block in split_into_blocks(image, rows, columns):
        statistic, p_value, df = chi_square_p_value(block["image"])
        block_results.append({
            "row": block["row"],
            "column": block["column"],
            "bounds": block["bounds"],
            "statistic": statistic,
            "p_value": p_value,
            "degrees_of_freedom": df,
        })
    # Filtrerer resultaterne for at inkludere kun de blokke, hvor p-værdien er et tal (ikke NaN)
    valid_results = [r for r in block_results if np.isfinite(r["p_value"])]
    valid_results.sort(key=lambda r: r["p_value"], reverse=True)
    top_three = valid_results[:3]
    top_three_average = (
        float(np.mean([r["p_value"] for r in top_three]))
        if top_three else float("nan")
    )
    # Returnerer en ordbog med resultaterne for hele billedet, blokke og top tre gennemsnitlige p-værdier
    return {
        "width": width,
        "height": height,
        "grid": (rows, columns),
        "whole_image": {
            "statistic": full_statistic,
            "p_value": full_p,
            "degrees_of_freedom": full_df,
        },
        "blocks": block_results,
        "sorted_blocks": valid_results,
        "top_three_average": top_three_average,
    }

def print_report(results: dict) -> None:
    rows, columns = results["grid"]
    print("\n CHI-SQUARE ANALYSIS ")
    print(f"Image: {results['width']} x {results['height']} pixels")
    print(f"Blocks: {rows} x {columns} ({rows * columns} total)")

    whole = results["whole_image"]
    print("\nWhole image:")
    print(f"  Chi-square: {whole['statistic']:.6f}")
    print(f"  p-value:    {whole['p_value']:.6g}")
    print(f"  df:         {whole['degrees_of_freedom']}")

    print("\nBlock results:")
    #printer resultaterne for hver blok, herunder deres position, grænser og p-værdi
    for block in results["blocks"]:
        x0, y0, x1, y1 = block["bounds"]
        p_value = block["p_value"]
        p_text = f"{p_value:.6g}" if np.isfinite(p_value) else "not enough data"
        print(
            f"  Block ({block['row']}, {block['column']}) "
            f"x={x0}:{x1}, y={y0}:{y1} -> p={p_text}"
        )
    #sorter blokke efter p-værdi og udskriver den højeste p-værdi og gennemsnittet af de tre bedste p-værdier
    sorted_blocks = results["sorted_blocks"]
    if sorted_blocks:
        best = sorted_blocks[0]
        print("\nHighest block p-value:")
        print(
            f"  p={best['p_value']:.6g} at "
            f"row {best['row']}, column {best['column']} "
            f"(bounds={best['bounds']})"
        )
        print("\nTop-three average p-value:")
        print(f"  {results['top_three_average']:.6g}")
    else:
        print("\nNo blocks had enough valid observations for a p-value.")

    print("\nNote: A p-value is not the probability that hidden data is present.")

#definere main-funktionen, der håndterer kommandolinjeargumenter og udfører analysen
if __name__ == "__main__":
    #test for at sikre, at scriptet kun køres direkte og ikke importeres som et modul
    print("Programmet starter!")
    #importerer argparse-biblioteket, som bruges til at håndtere kommandolinjeargumenter
    import argparse
    #opretter en argumentparser med en beskrivelse af programmet
    parser = argparse.ArgumentParser(description="Block-based Chi-square steganalysis")
    parser.add_argument("image", nargs="?", default="mitbillede.png")
    args = parser.parse_args()
    #tjekker om den angivne billedsti er en fil, hvis ikke udskrives en fejlmeddelelse
    if not Path(args.image).is_file():
        parser.error(f"Image not found: {args.image}")

    #printer analysen af det angivne billede
    print_report(analyse_image(args.image))