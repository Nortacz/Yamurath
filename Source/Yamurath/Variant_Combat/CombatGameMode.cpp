// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "Variant_Combat/CombatGameMode.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerStart.h"
#include "Engine/World.h"
#include "Combat/MetinHUD.h"
#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Misc/ConfigCacheIni.h"
#include "Particles/ParticleSystem.h"
#include "Particles/ParticleSystemComponent.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "Yamurath.h"

ACombatGameMode::ACombatGameMode()
{
	HUDClass = AMetinHUD::StaticClass();
}

void ACombatGameMode::BeginPlay()
{
	Super::BeginPlay();

	// create each additional local player.
	// Player 0 will be created automatically as part of regular game init
	for (int32 i = 2; i <= NumberOfLocalPlayers; ++i)
	{
		UGameplayStatics::CreatePlayer(GetWorld(), -1, true);
	}

	SetSoundLevel(GetSoundLevel());
	UGameplayStatics::PlaySound2D(this, Sounds.FindRef(FName("Hudba")), 0.35f);
	UGameplayStatics::PlaySound2D(this, Sounds.FindRef(FName("Okoli")), 0.25f);
}

void ACombatGameMode::PlaySfx(const AActor* Source, FName Name, float Volume, float Pitch)
{
	if (const ACombatGameMode* Mode = Source->GetWorld()->GetAuthGameMode<ACombatGameMode>())
	{
		// the trailer is recorded without sound, Tools/make_film.py mixes it from this line
		UE_LOG(LogYamurath, Verbose, TEXT("ZVUK %s %.3f %.2f %.2f %.0f"), *Name.ToString(), Source->GetWorld()->GetTimeSeconds(), Volume, Pitch,
			FVector::Dist(Source->GetActorLocation(), UGameplayStatics::GetPlayerCameraManager(Source, 0)->GetCameraLocation()));
		UGameplayStatics::PlaySoundAtLocation(Source, Mode->Sounds.FindRef(Name), Source->GetActorLocation(), Volume, Pitch * FMath::FRandRange(0.94f, 1.06f));
	}
}

UTexture2D* ACombatGameMode::FindArt(const UObject* Context, FName Name)
{
	const ACombatGameMode* Mode = Context->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	return Mode ? Mode->Art.FindRef(Name) : nullptr;
}

UMaterialInterface* ACombatGameMode::FindUIMaterial(const UObject* Context, FName Name)
{
	const ACombatGameMode* Mode = Context->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	return Mode ? Mode->UIMaterials.FindRef(Name) : nullptr;
}

UParticleSystemComponent* ACombatGameMode::PlayFx(AActor* Source, FName Name, const FVector& Offset, float Scale, bool bFollow)
{
	const ACombatGameMode* Mode = Source->GetWorld()->GetAuthGameMode<ACombatGameMode>();
	UParticleSystem* System = Mode ? Mode->Particles.FindRef(Name) : nullptr;

	if (!System)
	{
		return nullptr;
	}

	const FVector Location = Source->GetActorLocation() + Source->GetActorRotation().RotateVector(Offset);
	UParticleSystemComponent* Fx = bFollow
		? UGameplayStatics::SpawnEmitterAttached(System, Source->GetRootComponent(), NAME_None, Location, Source->GetActorRotation(), FVector(Scale), EAttachLocation::KeepWorldPosition)
		: UGameplayStatics::SpawnEmitterAtLocation(Source->GetWorld(), System, Location, Source->GetActorRotation(), FVector(Scale));

	// some of them loop forever, the skill does not
	if (Fx && System->IsLooping())
	{
		FTimerHandle Timer;
		Source->GetWorldTimerManager().SetTimer(Timer, FTimerDelegate::CreateWeakLambda(Fx, [Fx] { Fx->DeactivateSystem(); }), 0.9f, false);
	}
	return Fx;
}

int32 ACombatGameMode::GetSoundLevel()
{
	int32 SoundLevel = 2;
	GConfig->GetInt(TEXT("Yamurath"), TEXT("SoundLevel"), SoundLevel, GGameUserSettingsIni);
	return FMath::Clamp(SoundLevel, 0, 2);
}

void ACombatGameMode::SetSoundLevel(int32 SoundLevel)
{
	if (SoundLevel != GetSoundLevel())
	{
		GConfig->SetInt(TEXT("Yamurath"), TEXT("SoundLevel"), SoundLevel, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}

	const float Volumes[] = { 0.0f, 0.35f, 1.0f };
	if (FAudioDeviceHandle Device = GEngine->GetMainAudioDevice())
	{
		Device->SetTransientPrimaryVolume(Volumes[SoundLevel]);
	}
}

AActor* ACombatGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	// build the current player tag
	FName PlayerTag = FName(*FString::Printf(TEXT("Player%d"), CurrentPlayerStartAssignment));

	// find all player starts with the matching player tag
	TArray<AActor*> PlayerStarts;

	UGameplayStatics::GetAllActorsOfClassWithTag(GetWorld(), APlayerStart::StaticClass(), PlayerTag, PlayerStarts);

	// increment the player start assignment index
	++CurrentPlayerStartAssignment;

	// if no PlayerStarts were found, default to all PlayerStarts instead
	if (PlayerStarts.IsEmpty())
	{
		UGameplayStatics::GetAllActorsOfClass(GetWorld(), APlayerStart::StaticClass(), PlayerStarts);
	}

	// have we found at least one PlayerStart?
	if (!PlayerStarts.IsEmpty())
	{
		return PlayerStarts[ FMath::RandRange(0, PlayerStarts.Num() - 1) ];
	}

	// no PlayerStarts in the level
	return nullptr;
}
