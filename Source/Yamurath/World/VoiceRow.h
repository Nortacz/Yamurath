#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "VoiceRow.generated.h"

class USoundBase;

/** Jedna namluvena veta v tabulce DT_Voices, plni ji Tools/make_voices.py. Radek se jmenuje <ukol>_Nabidka, _Cekani, _Dik nebo <postava>_Pozdrav. */
USTRUCT(BlueprintType)
struct FVoiceRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Kolik hodnot Mouth je na vterinu */
	static constexpr float Rate = 20.0f;

	/** Nacte se az ve chvili, kdy ji nekdo rika */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Voice")
	TSoftObjectPtr<USoundBase> Sound;

	/** Otevreni ust 0 az 255 behem vety, spoctene z hlasitosti nahravky */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Voice")
	TArray<uint8> Mouth;
};
