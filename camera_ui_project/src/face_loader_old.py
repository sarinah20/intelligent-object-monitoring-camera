import os
import face_recognition

FACE_DIR = "assets/authorized_faces"

known_encodings = []
known_names = []


def load_known_faces():
    global known_encodings, known_names

    known_encodings = []
    known_names = []

    if not os.path.exists(FACE_DIR):
        os.makedirs(FACE_DIR)
        print(f"[INFO] Created {FACE_DIR}. Add authorized face images here.")
        return

    valid_extensions = (".jpg", ".jpeg", ".png")

    for file in os.listdir(FACE_DIR):
        if not file.lower().endswith(valid_extensions):
            continue

        filepath = os.path.join(FACE_DIR, file)

        try:
            image = face_recognition.load_image_file(filepath)
            encodings = face_recognition.face_encodings(image)

            if not encodings:
                print(f"[WARNING] No face found in {file}, skipping.")
                continue

            known_encodings.append(encodings[0])
            known_names.append(os.path.splitext(file)[0].capitalize())

        except Exception as e:
            print(f"[ERROR] Failed to load {file}: {e}")


def identify_face(frame):
    if not known_encodings:
        return [], []

    rgb = frame[:, :, ::-1]

    face_locations = face_recognition.face_locations(rgb)
    face_encodings = face_recognition.face_encodings(rgb, face_locations)

    names = []

    for encoding in face_encodings:
        distances = face_recognition.face_distance(
            known_encodings,
            encoding
        )

        if len(distances) == 0:
            names.append("Unknown")
            continue

        best_index = distances.argmin()

        if distances[best_index] < 0.50:
            names.append(known_names[best_index])
        else:
            names.append("Unknown")

    return face_locations, names


# Load all authorized faces when module is imported
load_known_faces()




