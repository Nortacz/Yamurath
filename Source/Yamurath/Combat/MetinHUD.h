#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "MetinHUD.generated.h"

class UFont;
class UStatsComponent;

/** Kresli vse, co visi ve svete: cisla poskozeni, jmena monster a popisky lootu. Primo na platno, takze to nic nestoji ani pri desitkach monster. */
UCLASS()
class AMetinHUD : public AHUD
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UFont> LabelFont;

public:

	AMetinHUD();

	/** Ukaze cislo nad mistem zasahu. Zasah hrace je cerveny, zasah nepritele zluty. */
	static void ShowDamage(const AActor* Victim, const FVector& Location, float Damage);

	/** Velka zprava uprostred nahore */
	static void ShowMessage(const UObject* World, const FString& Text, const FLinearColor& Color);

	virtual void DrawHUD() override;

private:

	void DrawLabel(const FString& Text, const FVector2D& Position, const FLinearColor& Color, int32 Size);
	void DrawNameplate(const UStatsComponent* Stats, const FVector& Location, bool bAngry);

	struct FDamageNumber
	{
		FVector Location;
		FString Text;
		FLinearColor Color;
		double SpawnTime;
	};

	TArray<FDamageNumber> Numbers;

	FString Message;
	FLinearColor MessageColor = FLinearColor::White;
	double MessageTime = -100.0;
};