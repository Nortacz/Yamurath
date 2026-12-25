#include "World/Scatter.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"

AScatter::AScatter()
{
	Instances = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Instances"));
	Instances->SetMobility(EComponentMobility::Static);

	// kamera pod stromy neposkakuje
	Instances->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Instances;
}

void AScatter::BeginPlay()
{
	Super::BeginPlay();

	Instances->bEnableDensityScaling = bThinOutOnLowQuality;
	Instances->UpdateDensityScaling();
}
