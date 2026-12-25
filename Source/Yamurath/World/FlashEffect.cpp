#include "World/FlashEffect.h"
#include "CombatGameMode.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Scalability.h"

AFlashEffect::AFlashEffect()
{
	PrimaryActorTick.bCanEverTick = true;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	RootComponent = Mesh;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Mesh);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetVisibility(false);
	Light->SetCastShadows(false);

	Seal = CreateDefaultSubobject<UDecalComponent>(TEXT("Seal"));
	Seal->SetupAttachment(Mesh);
	Seal->SetRelativeRotation(FRotator(-90.0f, 0.0f, 0.0f));
	Seal->SetVisibility(false);
}

void AFlashEffect::SpawnSeal(AActor* Source, FName Sign, const FLinearColor& Color, float Radius, float Duration, bool bFollow)
{
	UTexture2D* Picture = ACombatGameMode::FindArt(Source, Sign);
	UMaterialInterface* Look = ACombatGameMode::FindUIMaterial(Source, "Znak");
	if (!Picture || !Look)
	{
		return;
	}

	AFlashEffect* Effect = Source->GetWorld()->SpawnActor<AFlashEffect>(Source->GetActorLocation() - FVector(0.0f, 0.0f, 80.0f), FRotator::ZeroRotator);
	Effect->Duration = Duration;
	Effect->Material = UMaterialInstanceDynamic::Create(Look, Effect);
	Effect->Material->SetVectorParameterValue(FName("Color"), Color);
	Effect->Material->SetTextureParameterValue(FName("Seal"), Picture);
	Effect->Seal->DecalSize = FVector(120.0f, Radius, Radius);
	Effect->Seal->SetDecalMaterial(Effect->Material);
	Effect->Seal->SetVisibility(true);
	Effect->SetLifeSpan(Duration);

	if (bFollow)
	{
		Effect->AttachToActor(Source, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void AFlashEffect::SpawnLight(AActor* Source, const FLinearColor& Color, float Brightness, float Radius, float Duration, bool bFollow)
{
	AFlashEffect* Effect = Source->GetWorld()->SpawnActor<AFlashEffect>(Source->GetActorLocation() + FVector(0.0f, 0.0f, 90.0f), FRotator::ZeroRotator);
	Effect->Duration = Duration;
	Effect->Brightness = Brightness;
	Effect->Light->SetAttenuationRadius(Radius);
	Effect->Light->SetLightColor(Color);
	Effect->Light->SetIntensity(0.0f);
	Effect->Light->SetCastShadows(Scalability::GetQualityLevels().ShadowQuality >= 2);
	Effect->Light->SetVisibility(true);
	Effect->SetLifeSpan(Duration);

	if (bFollow)
	{
		Effect->AttachToActor(Source, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void AFlashEffect::Spawn(UWorld* World, UStaticMesh* Shape, const FVector& Location, const FLinearColor& Color, const FVector& StartScale, const FVector& EndScale, float Duration, AActor* Follow)
{
	const ACombatGameMode* Mode = World->GetAuthGameMode<ACombatGameMode>();
	if (!Shape || !Mode || !Mode->GlowMaterial)
	{
		return;
	}

	AFlashEffect* Effect = World->SpawnActor<AFlashEffect>(Location, FRotator::ZeroRotator);
	Effect->StartScale = StartScale;
	Effect->EndScale = EndScale;
	Effect->Duration = Duration;
	Effect->Mesh->SetStaticMesh(Shape);
	Effect->Mesh->SetWorldScale3D(StartScale);
	Effect->Material = Effect->Mesh->CreateDynamicMaterialInstance(0, Mode->GlowMaterial);
	Effect->Material->SetVectorParameterValue(FName("Color"), Color);
	Effect->SetLifeSpan(Duration);

	if (Follow)
	{
		Effect->AttachToActor(Follow, FAttachmentTransformRules::KeepWorldTransform);
	}
}

void AFlashEffect::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Age += DeltaSeconds;
	const float Alpha = FMath::Min(1.0f, Age / Duration);

	if (!Material)
	{
		Light->SetIntensity(Brightness * FMath::Min(1.0f, Age * 14.0f) * FMath::Square(1.0f - Alpha));
		return;
	}

	if (Seal->IsVisible())
	{
		// kruh se rozvine a na konci pohasne
		const float Grown = FMath::InterpEaseOut(0.35f, 1.0f, FMath::Min(1.0f, Age * 4.0f), 3.0f);
		Seal->SetRelativeScale3D(FVector(1.0f, Grown, Grown));
		Material->SetScalarParameterValue(FName("Opacity"), FMath::Min3(1.0f, Age * 6.0f, (Duration - Age) * 2.2f));
		return;
	}

	// rychly nastup, pomale dozneni
	Mesh->SetWorldScale3D(FMath::Lerp(StartScale, EndScale, FMath::Sqrt(Alpha)));
	Material->SetScalarParameterValue(FName("Opacity"), 1.0f - Alpha);
}