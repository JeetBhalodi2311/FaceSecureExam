import os
# Suppress TensorFlow info messages using the oneDNN variable
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import cv2
import numpy as np
import tensorflow as tf
from keras_facenet import FaceNet
from mtcnn import MTCNN

# Initialize models globally to avoid reloading
embedder = None
detector = None

def init_models():
    global embedder, detector
    if embedder is None:
        embedder = FaceNet()
    if detector is None:
        detector = MTCNN()
    print("Core models loaded.")

def extract_face(image_array, required_size=(160, 160)):
    """
    Detects face in an image array (RGB) and returns the resized face.
    Returns None if no face is detected.
    """
    if detector is None:
        init_models()
        
    try:
        if image_array is None or image_array.size == 0:
            print("Error: Empty image array passed to extract_face")
            return None

        # Resize if image is too large (optimization for CPU)
        height, width, _ = image_array.shape
        # print(f"Processing image shape: {width}x{height}")

        if width > 800:
            scale = 800 / width
            new_height = int(height * scale)
            image_array = cv2.resize(image_array, (800, new_height))
        
        # Convert BGR to RGB (MTCNN expects RGB)
        # OpenCV loads as BGR, but MTCNN uses PIL-style RGB
        image_rgb = cv2.cvtColor(image_array, cv2.COLOR_BGR2RGB)

        # MTCNN Detection
        results = detector.detect_faces(image_rgb)
        
        if not results:
            print("MTCNN: No faces detected.")
            return None
        
        # Get the bounding box of the first face
        # Select the face with highest confidence or largest area? Default is confident one.
        x1, y1, width, height = results[0]['box']
        
        # Fix negative coordinates
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = x1 + width, y1 + height
        
        # Extract the face
        face = image_rgb[y1:y2, x1:x2]
        
        if face.size == 0:
            return None
            
        face = cv2.resize(face, required_size)
        return face

    except Exception as e:
        print(f"Error in extract_face: {e}")
        return None

def get_embedding(face_pixels):
    """
    Generates embedding for the face using keras-facenet.
    IMPORTANT: keras-facenet expects raw RGB pixels (0-255).
    It handles standardization internally. Do NOT manually scale!
    """
    if embedder is None:
        init_models()
        
    try:
        # keras-facenet expects input shape (batch, 160, 160, 3) 
        # and raw values in [0, 255]
        samples = np.expand_dims(face_pixels, axis=0)
        
        # This returns an already L2-normalized 512-D vector
        embeddings = embedder.embeddings(samples)
        return embeddings[0]
            
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

def verify_user(live_face_img, registered_embedding, threshold=0.75):
    """
    Compares live face image with registered embedding.
    Using threshold 0.75 for FaceNet Euclidean distance.
    (Normal range is 0.0 to 1.1 for matches).
    """
    if live_face_img is None:
        return False, 99.9, "No image provided"
    
    # Validate registered embedding
    if registered_embedding is None:
        return False, 99.9, "No registered face data found. Please re-register."
    
    if not isinstance(registered_embedding, np.ndarray):
        try:
            registered_embedding = np.array(registered_embedding)
        except Exception:
            return False, 99.9, "Corrupted face data. Please re-register."
            
    if detector is None:
        init_models()
        
    try:
        # Convert BGR to RGB for detection
        image_rgb = cv2.cvtColor(live_face_img, cv2.COLOR_BGR2RGB)
        results = detector.detect_faces(image_rgb)
        
        if not results:
            return False, 99.9, "No face detected"
            
        if len(results) > 1:
            return False, 0.0, "Multiple faces detected! Exam invalidated."
            
        # Extract the single face
        x, y, w, h = results[0]['box']
        x, y = max(0, x), max(0, y)
        face = image_rgb[y:y+h, x:x+w]
        
        if face.size == 0:
            return False, 99.9, "Face extraction failed"
            
        face = cv2.resize(face, (160, 160))
        
        # Get live embedding (keras-facenet expects RGB pixels 0-255)
        live_embedding = get_embedding(face)
        
        # Validate live embedding
        if live_embedding is None:
            return False, 99.9, "Could not process live face. Please try again."

        # Calculate Euclidean distance directly (embeddings are internally normalized)
        dist = np.linalg.norm(live_embedding - registered_embedding)
        
        print(f"DEBUG: Distance = {dist:.4f} | Thresh = {threshold}")
        
        if dist < threshold:
            return True, dist, "Verified"
        else:
            return False, dist, "Face mismatch"
            
    except Exception as e:
        print(f"Error in verification: {e}")
        return False, 99.9, f"System Error: {str(e)}"
