"""Add speaker labels to the raw transcript."""
import re

INPUT = r"D:\Placement\Companies\clara ai\transcript.txt"
OUTPUT = r"D:\Placement\Companies\clara ai\clara-pipeline\inputs\demo\account_001_demo.txt"

with open(INPUT, "r", encoding="utf-8") as f:
    lines = [l.rstrip("\r\n") for l in f.readlines()]

speaker = {}

for ln in [1, 2, 5, 6]:
    speaker[ln] = "Nick"

bharat_lines = [7, 9, 11, 13, 14, 16, 18, 20, 22, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48,
                51, 53, 55, 57, 59, 61, 64, 66, 68, 70, 72, 74, 76, 78, 80, 82, 84, 85, 87, 88,
                90, 92, 94, 96, 98, 100, 102, 104, 106, 108, 110, 112, 114, 116, 118, 120, 122, 124,
                126, 128, 130,
                150, 153, 155, 157, 159, 161, 163, 165, 166, 168, 170, 172, 174, 176, 177, 179, 181,
                183, 185, 187, 189, 191, 193, 195, 197, 199, 201, 203, 205, 207, 209, 211, 213, 215,
                232, 238, 239, 240, 242, 244, 246, 247, 249, 251, 253, 255, 257, 259, 261, 263, 264,
                266, 268, 270, 272, 274, 276, 278, 280, 281, 282, 284, 286, 288, 290, 291, 292, 294,
                296, 298, 300, 302, 304, 305, 306, 308, 309, 310, 312, 314, 316, 318, 320, 321, 323,
                325, 327, 329, 331, 333, 335, 337, 339, 341, 343, 345, 347, 349, 351, 353, 355, 357,
                359, 361, 363, 365, 366, 368, 370, 372, 374, 376, 377, 378, 380, 382, 384, 386, 388]

ben_lines = [3, 4, 8, 10, 12, 15, 17, 19, 21, 23, 24, 25, 27, 29, 31, 33, 35, 37, 39, 41, 43, 45,
             47, 49, 50, 52, 54, 56, 58, 60, 62, 63, 65, 67, 69, 71, 73, 75, 77, 79, 81, 83, 86, 89,
             91, 93, 95, 97, 99, 101, 103, 105, 107, 109, 111, 113, 115, 117, 119, 121, 123, 125, 127,
             129, 131,
             133, 135, 137, 139, 141, 143, 145, 147, 149,
             152, 154, 156, 158, 160, 162, 164, 167, 169, 171, 173, 175, 178, 180, 182, 184, 186, 188,
             190, 192, 194, 196, 198, 200, 202, 204, 206, 208, 210, 212, 214,
             216, 218, 220, 223, 225, 227, 229, 231, 233, 235, 237,
             241, 243, 245, 248, 250, 252, 254, 256, 258, 260, 262, 265, 267, 269, 271, 273, 275, 277,
             279, 283, 285, 287, 289, 293, 295, 297, 299, 301, 303, 307, 311, 313, 315, 317, 319, 322,
             324, 326, 328, 330, 332, 334, 336, 338, 340, 342, 344, 346, 348, 350, 352, 354, 356, 358,
             360, 362, 364, 367, 369, 371, 373, 375, 379, 381, 383, 385, 387]

clara_lines = [132, 134, 136, 138, 140, 142, 144, 146, 148, 151,
               217, 219, 221, 222, 224, 226, 228, 230, 234, 236]

for ln in bharat_lines:
    speaker[ln] = "Bharat"
for ln in ben_lines:
    speaker[ln] = "Ben"
for ln in clara_lines:
    speaker[ln] = "Clara AI"

header = "[Demo Call Transcript - Ben's Electric Solutions]\nDate: January 8, 2026\nParticipants: Nick (Clara AI Sales), Bharat (Clara AI Solutions), Ben Penoyer (Client), Clara AI (Demo Agent)\nCall Type: Demo Call\n\n"

out_lines = [header]
for i, line in enumerate(lines, 1):
    s = speaker.get(i, "")
    if s and line.strip():
        out_lines.append(f"{s}: {line}\n")
    elif line.strip():
        out_lines.append(f"{line}\n")
    else:
        out_lines.append("\n")

with open(OUTPUT, "w", encoding="utf-8") as f:
    f.writelines(out_lines)

print(f"Done - wrote {len(out_lines)} lines to output")
