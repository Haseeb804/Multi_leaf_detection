import type { ChatAnswer, Language, Prediction, Recommendation } from "./types";

export const mockPrediction: Prediction = {
  status: "ok", request_id: "mock-mango-001", inference_ms: 84,
  crop_prediction: "Mango", crop_confidence: 0.991,
  crop_candidates: [{ crop: "mango", probability: 0.991 }, { crop: "onion", probability: 0.006 }, { crop: "sugarcane", probability: 0.003 }],
  crop: "Mango", disease: "Anthracnose", disease_display: "Anthracnose", is_healthy: false,
  disease_confidence: 0.944,
  top3_diseases: [{ disease: "Anthracnose", probability: 0.944 }, { disease: "Die_Back", probability: 0.031 }, { disease: "Powdery_Mildew", probability: 0.014 }],
  reliability: { level: "high", class_test_f1: 0.993, class_test_support: 71, crop_model: { test_accuracy: 0.993, test_f1_macro: 0.993, n_test: 572 }, warnings: [] },
};

export const mockOnionPrediction: Prediction = {
  ...mockPrediction, request_id: "mock-onion-001", crop_prediction: "Onion", crop: "Onion",
  crop_confidence: 0.94, crop_candidates: [{ crop: "onion", probability: 0.94 }, { crop: "mango", probability: 0.04 }, { crop: "sugarcane", probability: 0.02 }],
  disease: "purple blotch", disease_display: "Purple blotch", disease_confidence: 0.62, is_healthy: false,
  top3_diseases: [{ disease: "purple blotch", probability: 0.62 }, { disease: "Iris yellow virus", probability: 0.21 }, { disease: "healthy", probability: 0.11 }],
  reliability: { level: "low", class_test_f1: 0, class_test_support: 2, crop_model: { test_accuracy: 0.595, test_f1_macro: 0.343, n_test: 116 }, warnings: ["The onion model has limited accuracy; treat this as a hint and confirm with an expert.", "There were very few test images for this class."] },
};

export const mockUncertainPrediction: Prediction = {
  status: "uncertain_crop", request_id: "mock-uncertain-001", inference_ms: 61,
  crop_prediction: "Onion", crop_confidence: 0.41,
  crop_candidates: [{ crop: "onion", probability: 0.41 }, { crop: "mango", probability: 0.35 }, { crop: "sugarcane", probability: 0.24 }],
  disease: null, message: "Crop confidence is below the decision threshold. Retake the photo with one supported leaf.",
};

export const mockError: Error = new Error("Could not read the image. Try a JPG, PNG, or WEBP photo under 10 MB.");

export const mockHealthyPrediction: Prediction = {
  ...mockPrediction, request_id: "mock-healthy-001", disease: "Healthy", disease_display: "Healthy", is_healthy: true,
  top3_diseases: [{ disease: "Healthy", probability: 0.94 }, { disease: "Anthracnose", probability: 0.03 }, { disease: "Die_Back", probability: 0.02 }],
};

export function mockRecommendation(prediction: Prediction, language: Language = "en"): Recommendation {
  return {
    status: "ok", grounded: true, crop: prediction.crop ?? "Mango", disease: prediction.disease ?? "Anthracnose",
    disease_display: prediction.disease_display ?? "Anthracnose", language,
    summary: "The retrieved sources describe anthracnose as a fungal disease that can affect mango leaves and fruit [1]. Confirm the diagnosis locally before taking action.",
    symptoms: ["Dark, irregular leaf lesions may appear during humid conditions [1]."],
    immediate_actions: ["Remove fallen, badly affected plant material and avoid moving it between trees [1]."],
    organic_options: ["Not found in the retrieved sources."], chemical_options: [],
    prevention: ["Improve airflow through careful pruning and monitor new growth after wet weather [1]."],
    when_to_consult_expert: "Seek local advice if symptoms spread quickly or affect several trees.",
    sources: [{ id: 1, title: "Mango anthracnose overview", publisher: "Agricultural extension reference", url: "https://example.org/mango-anthracnose", snippet: "Anthracnose is associated with Colletotrichum fungi and can affect mango leaves and fruit.", kind: "local", year: 2024, cited: true }],
    model: "mock", generated_at: new Date().toISOString(), cached: false,
    disclaimer: "AI-generated advice based on retrieved sources. Verify with a local agricultural extension officer before applying any chemical; follow the product label and local regulations.",
  };
}

export const mockChat: ChatAnswer = { status: "ok", answer: "The retrieved sources do not confirm neem oil for this case. Ask your local agricultural extension officer before applying a treatment [1].", sources: mockRecommendation(mockPrediction).sources, grounded: true };