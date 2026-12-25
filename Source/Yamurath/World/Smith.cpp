#include "World/Smith.h"
#include "Animation/AnimSequence.h"
#include "HAL/IConsoleManager.h"
#include "Scalability.h"
#include "CombatGameMode.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "World/FaceAnim.h"
#include "World/FlashEffect.h"
#include "World/VoiceRow.h"

/** Dal se postava nekresli, v cm */
static constexpr float DrawDistance = 12000.0f;

/** Odkud se postava diva na hrace, v cm */
static constexpr float LookDistance = 700.0f;

ASmith::ASmith()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(45.0f, 90.0f);
	Capsule->SetCollisionProfileName(FName("BlockAll"));
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Capsule;

	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	Mesh->SetRelativeLocationAndRotation(FVector(0.0f, 0.0f, -90.0f), FRotator(0.0f, -90.0f, 0.0f));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->bDisableClothSimulation = true; // proc, viz AMonster
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	Portrait = CreateDefaultSubobject<UCameraComponent>(TEXT("Portrait"));
	Portrait->SetupAttachment(Capsule);
	Portrait->SetFieldOfView(38.0f);
	Portrait->SetConstraintAspectRatio(false);
	Portrait->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
	Portrait->PostProcessSettings.DepthOfFieldFstop = 2.0f;
	Portrait->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	// slunce by svetlou kuzi vypalilo do zluta
	Portrait->PostProcessSettings.bOverride_ColorGain = true;
	Portrait->PostProcessSettings.ColorGain = FVector4(0.70, 0.73, 0.82, 1.0);

	// jinak je tvar pod kloboukem ve tme
	PortraitLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("PortraitLight"));
	PortraitLight->SetupAttachment(Portrait);
	PortraitLight->SetInnerConeAngle(14.0f);
	PortraitLight->SetOuterConeAngle(32.0f);
	PortraitLight->SetSourceRadius(9.0f);
	PortraitLight->SetAttenuationRadius(320.0f);
	PortraitLight->SetIntensityUnits(ELightUnits::Candelas);
	PortraitLight->SetIntensity(3.2f);
	PortraitLight->SetLightColor(FLinearColor(1.0f, 0.90f, 0.79f));
	PortraitLight->SetVisibility(false);
	PortraitRim = CreateDefaultSubobject<UPointLightComponent>(TEXT("PortraitRim"));
	PortraitRim->SetupAttachment(Portrait);
	PortraitRim->SetCastShadows(false);
	PortraitRim->SetSourceRadius(6.0f);
	PortraitRim->SetAttenuationRadius(150.0f);
	PortraitRim->SetIntensityUnits(ELightUnits::Candelas);
	PortraitRim->SetIntensity(1.3f);
	PortraitRim->SetLightColor(FLinearColor(0.70f, 0.84f, 1.0f));
	PortraitRim->SetVisibility(false);
}

void ASmith::BeginPlay()
{
	Super::BeginPlay();

	Mesh->SetCullDistance(DrawDistance);
	// kuze se z disku nacita i par vterin, zacit uz kdyz hrdina prichazi, jinak by rozhovor zacal s rozmazanou tvari
	FTimerHandle Nearby;
	GetWorldTimerManager().SetTimer(Nearby, FTimerDelegate::CreateWeakLambda(this, [this]()
	{
		const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
		if (Player && FVector::DistSquared(Player->GetActorLocation(), GetActorLocation()) < FMath::Square(1500.0))
		{
			PrestreamTextures(3.0f, true);
		}
	}), 1.0f, true);
	Face = UFaceAnim::Play(Mesh, Idle);
	if (Face)
	{
		Face->Shape = Shape;
	}
	Mesh->SetOverlayMaterial(Glow);
	for (const FSmithPart& Part : Parts)
	{
		if (!Part.Mesh)
		{
			continue;
		}
		USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
		Body->SetupAttachment(Mesh);
		Body->SetSkeletalMesh(Part.Mesh);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetReceivesDecals(false);
		Body->SetOverlayMaterial(Glow);
		Body->SetCullDistance(DrawDistance);
		Body->RegisterComponent();
		Body->SetLeaderPoseComponent(Mesh);

		const TArray<FName> Names = Body->GetMaterialSlotNames();
		for (int32 Index = 0; Index < Names.Num(); ++Index)
		{
			const FString Name = Names[Index].ToString();
			const bool bShow = Part.Slots.IsEmpty() || Part.Slots.ContainsByPredicate([&Name](const FString& Start) { return Name.StartsWith(Start); });
			for (int32 Lod = 0; Lod < Part.Mesh->GetLODNum(); ++Lod)
			{
				Body->ShowMaterialSection(Index, INDEX_NONE, bShow, Lod);
			}
		}
	}
	for (const FName& Bone : HiddenBones)
	{
		Mesh->HideBoneByName(Bone, PBO_None);
	}
}

void ASmith::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const float Position = Mesh->GetPosition();
	for (const float Strike : Strikes)
	{
		// pri rozhovoru nekuje
		if (!PortraitLight->IsVisible() && LastPosition < Strike && Position >= Strike)
		{
			// 66 cm pred kovarem je vrch kovadliny
			ACombatGameMode::PlayFx(this, "Jiskry", FVector(66.0, 0.0, 4.0), 0.5f);
			ACombatGameMode::PlaySfx(this, FName("Kovadlina"), 0.25f, 1.1f);
			AFlashEffect::SpawnLight(this, FLinearColor(1.0f, 0.5f, 0.15f), 6.0f, 400.0f, 0.25f);
		}
	}
	LastPosition = Position;

	if (!Face)
	{
		return;
	}
	float Mouth = 0.0f;
	if (Speech)
	{
		const int32 Step = FMath::FloorToInt(SpeechTime * FVoiceRow::Rate);
		Mouth = Speech->Mouth.IsValidIndex(Step) ? Speech->Mouth[Step] / 255.0f : 0.0f;
		SpeechTime += DeltaSeconds;
		if (Step >= Speech->Mouth.Num())
		{
			Speech = nullptr;
		}
	}
	Face->Mouth = FMath::FInterpTo(Face->Mouth, Mouth, DeltaSeconds, 20.0f);

	FVector2f Look = FVector2f::ZeroVector;
	const bool bPortrait = PortraitLight->IsVisible();
	if (const APawn* Hero = UGameplayStatics::GetPlayerPawn(this, 0); Hero && (bPortrait || FVector::Dist(Hero->GetActorLocation(), GetActorLocation()) < LookDistance))
	{
		const FRotator Turn = (Hero->GetActorLocation() - GetActorLocation()).Rotation() - GetActorRotation();
		const float Side = FRotator::NormalizeAxis(Turn.Yaw);
		// za zady se neotaci, vypadalo by to jako sova
		if (FMath::Abs(Side) < 100.0f)
		{
			Look = FVector2f(FMath::Clamp(Side, -55.0f, 55.0f), FMath::Clamp(static_cast<float>(Turn.Pitch), -15.0f, 15.0f));
		}
	}
	const FName Head("head");
	if (bPortrait && Mesh->GetBoneIndex(Head) != INDEX_NONE)
	{
		// do kamery: nektere animace uz hlavu natocenou maji, proto se dorovnava podle toho, kam oblicej opravdu miri
		const FVector Front = FTransform(Mesh->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Head)).InverseTransformVectorNoScale(FVector::YAxisVector);
		const FTransform Now = Mesh->GetSocketTransform(Head);
		const FRotator Miss = (Portrait->GetComponentLocation() - Now.GetLocation() - FVector(0.0, 0.0, 7.0)).Rotation() - Now.TransformVectorNoScale(Front).Rotation();
		Look.X = FMath::Clamp(Face->Look.X + static_cast<float>(FRotator::NormalizeAxis(Miss.Yaw)), -70.0f, 70.0f);
		Look.Y = FMath::Clamp(Face->Look.Y + static_cast<float>(FRotator::NormalizeAxis(Miss.Pitch)), -25.0f, 25.0f);
	}
	// pri reci hlavou trochu prikyvuje
	Look.Y += 3.0f * Face->Mouth * FMath::Sin(SpeechTime * 2.6f);
	Face->Look += (Look - Face->Look) * FMath::Min(1.0f, DeltaSeconds * 4.0f);
}

void ASmith::ShowPortrait(bool bShow)
{
	PortraitLight->SetVisibility(bShow);
	PortraitRim->SetVisibility(bShow);
	// v rozhovoru je kuze pres pul obrazu a nic jineho karta nema na praci, na Vysoke a lepsi proto smi prosvitat a vrhat stiny
	const bool bFine = Scalability::GetQualityLevels().GlobalIlluminationQuality >= 3;
	PortraitLight->SetCastShadows(bFine);
	if (IConsoleVariable* Skin = IConsoleManager::Get().FindConsoleVariable(TEXT("r.SubsurfaceScattering")))
	{
		if (bShow && bFine && SkinBefore < 0)
		{
			SkinBefore = Skin->GetInt();
			Skin->Set(1, ECVF_SetByScalability);
		}
		else if (!bShow && SkinBefore >= 0)
		{
			Skin->Set(SkinBefore, ECVF_SetByScalability);
			SkinBefore = -1;
		}
	}
	if (Face && TalkIdle)
	{
		Face->SetAnimationAsset(bShow ? TalkIdle : Idle);
		Face->SetPlaying(true);
		Mesh->TickAnimation(0.0f, false);
		Mesh->RefreshBoneTransforms();
	}
	if (bShow)
	{
		// cela hlava i s kloboukem do horni pulky obrazu, dole je okno s rozhovorem
		const FVector Head = Mesh->GetSocketLocation(FName("head"));
		const FVector Camera = Head + GetActorForwardVector() * PortraitDistance + GetActorRightVector() * PortraitDistance * 0.3f - FVector(0.0, 0.0, 1.0);
		const FVector Target = Head - FVector(0.0, 0.0, 6.8);
		Portrait->SetWorldLocationAndRotation(Camera, (Target - Camera).Rotation());
		Portrait->PostProcessSettings.DepthOfFieldFocalDistance = static_cast<float>(FVector::Dist(Camera, Head)) - 8.0f;
		// hlavni svetlo ze strany a jen kousek shora, aby se dostalo i pod klobouk, at nos, lici kosti a vrasky vrhaji stin (zepredu je tvar placata), druhe zezadu z opacne strany
		const FVector Ahead = GetActorForwardVector(), Right = GetActorRightVector();
		const FVector Key = Head + Ahead * 85.0 - Right * 70.0 + FVector(0.0, 0.0, 26.0);
		PortraitLight->SetWorldLocationAndRotation(Key, (Head + FVector(0.0, 0.0, 5.0) - Key).Rotation());
		PortraitRim->SetWorldLocation(Head - Ahead * 38.0 + Right * 42.0 + FVector(0.0, 0.0, 34.0));
	}
}

float ASmith::Say(FName Line)
{
	if (Voice.IsValid())
	{
		Voice->FadeOut(0.15f, 0.0f);
	}
	Voice.Reset();
	const ACombatGameMode* Mode = Line.IsNone() ? nullptr : GetWorld()->GetAuthGameMode<ACombatGameMode>();
	Speech = Mode && Mode->VoiceTable ? Mode->VoiceTable->FindRow<FVoiceRow>(Line, TEXT("Say"), false) : nullptr;
	SpeechTime = 0.0f;
	if (Speech)
	{
		Voice = UGameplayStatics::SpawnSoundAttached(Speech->Sound.LoadSynchronous(), Mesh, FName("head"), FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true);
	}
	return Speech ? Speech->Mouth.Num() / FVoiceRow::Rate : 0.0f;
}

float ASmith::GetMouth() const
{
	return Face ? Face->Mouth : 0.0f;
}
