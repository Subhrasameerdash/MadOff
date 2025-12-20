$PROJECT_ID = "gdg-agentathon"
$REGION = "us-central1"
$SERVICE_NAME = "bikeshield-app"
$IMAGE_NAME = "gcr.io/$PROJECT_ID/$SERVICE_NAME"

Write-Host "🚀 Starting Cloud Build..."
# Build container in the cloud (no local Docker needed)
gcloud builds submit --tag $IMAGE_NAME .

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Build Success! Deploying to Cloud Run..."
    
    # Deploy to Cloud Run (Allow unauthenticated for demo smoothness)
    gcloud run deploy $SERVICE_NAME `
        --image $IMAGE_NAME `
        --platform managed `
        --region $REGION `
        --allow-unauthenticated `
        --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION"
        
    if ($LASTEXITCODE -eq 0) {
        Write-Host "🎉 Deployment Complete!"
    } else {
        Write-Error "❌ Deployment Failed."
    }
} else {
    Write-Error "❌ Build Failed."
}
