#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/FaceAnim.h"
#include "Smith.generated.h"

class UAnimSequence;
class UAudioComponent;
class UCameraComponent;
class UCapsuleComponent;
class UPointLightComponent;
class USpotLightComponent;
class USkeletalMeshComponent;
struct FVoiceRow;

/** Vybrane casti jineho modelu na stejne kostre, treba hlava a ruce hrdiny */
USTRUCT(BlueprintType)
struct FSmithPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TObjectPtr<USkeletalMesh> Mesh;

	/** Zacatky nazvu materialu, ktere maji byt videt; prazdne = vsechny */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TArray<FString> Slots;
};

/** Postava, se kterou se da mluvit klavesou E, viz ACombatPlayerController::PickUp. Dava ukoly a kovar k tomu vylepsuje veci a prodava lektvary. */
UCLASS()
class ASmith : public AActor
{
	GENERATED_BODY()

public:

	ASmith();

	/** Z jake dalky se s ni da mluvit */
	static constexpr float TalkDistance = 350.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<USkeletalMeshComponent> Mesh;

	/** Zaber na tvar behem rozhovoru */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<UCameraComponent> Portrait;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components")
	TObjectPtr<USpotLightComponent> PortraitLight;

	/** Chladne svetlo zezadu, oddeli hlavu a vlasy od pozadi */
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UPointLightComponent> PortraitRim;

	/** Prosvitani kuze pred rozhovorem; mimo nej je vypnute kvuli rychlosti */
	int32 SkinBefore = -1;

	/** Z jake dalky je zaber, u vetsich postav a lidi v klobouku vic */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith", meta=(Units="cm"))
	float PortraitDistance = 140.0f;

	/** Podle nej ji najdou ukoly z DT_Quests */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	FName Id;

	/** Jmeno nad hlavou */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	FText Title;

	/** Co rekne, kdyz zadny ukol nema */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith", meta=(MultiLine=true))
	FText Greeting;

	/** Vylepsuje veci a prodava lektvary */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	bool bForge = false;

	/** Zare pres celou postavu, treba u ducha */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TObjectPtr<UMaterialInterface> Glow;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TObjectPtr<UAnimSequence> Idle;

	/** Postoj pri rozhovoru; kdyz chybi, pokracuje v Idle */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TObjectPtr<UAnimSequence> TalkIdle;

	/** Telo z puvodnich modelu, hybe se spolu s Mesh */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TArray<FSmithPart> Parts;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	FFaceShape Shape;

	/** Kosti modelu, ktere nemaji byt videt, treba zbran v ruce */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TArray<FName> HiddenBones;

	/** Namiri a rozsviti zaber na tvar, prepina na nej ACombatPlayerController::OpenTalk */
	void ShowPortrait(bool bShow);

	/** Rekne namluvenou vetu a hybe pri ni usty; None = zmlkne. Vraci, kolik vterin bude mluvit */
	float Say(FName Line);

	/** Jak moc jsou prave otevrena usta, 0 az 1 */
	float GetMouth() const;

protected:

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Kdy v animaci dopadne kladivo, ve vterinach; prazdne = jen stoji. Hodnoty dava Tools/prepare_smith.py */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Smith")
	TArray<float> Strikes;

private:

	float LastPosition = 0.0f;

	UPROPERTY()
	TObjectPtr<UFaceAnim> Face;

	/** Prave mluvi; po dohrani se smaze sam */
	TWeakObjectPtr<UAudioComponent> Voice;
	const FVoiceRow* Speech = nullptr;
	float SpeechTime = 0.0f;
};
