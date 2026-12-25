#include "Combat/ItemBonus.h"
#include "Combat/Language.h"

namespace
{
	struct FBonusKind
	{
		const TCHAR* Text;
		float Min;
		float Max;
		bool bWeapon;
		bool bArmor;
	};

	// ve stejnem poradi jako EItemBonus
	const FBonusKind Kinds[] = {
		{ TEXT("Útok +%.0f %%"), 4.0f, 12.0f, true, false },
		{ TEXT("Šance na kritický zásah +%.0f %%"), 3.0f, 9.0f, true, true },
		{ TEXT("Krade život: %.0f %% zásahu"), 1.0f, 4.0f, true, false },
		{ TEXT("Život +%.0f"), 20.0f, 80.0f, false, true },
		{ TEXT("Obrana +%.0f"), 1.0f, 6.0f, false, true },
		{ TEXT("Silnější proti zvířatům +%.0f %%"), 6.0f, 20.0f, true, true },
		{ TEXT("Silnější proti skřetům +%.0f %%"), 6.0f, 20.0f, true, true },
		{ TEXT("Silnější proti kamenům +%.0f %%"), 6.0f, 20.0f, true, true },
		{ TEXT("Štěstí na kořist +%.0f %%"), 5.0f, 20.0f, false, true } };
}

FString FItemBonus::Describe() const
{
	const int32 Index = static_cast<int32>(Kind);
	if (Index >= UE_ARRAY_COUNT(Kinds))
	{
		return FString();
	}
	return Tr(Kinds[Index].Text).Replace(TEXT("%.0f"), *FString::FromInt(FMath::RoundToInt(Value))).Replace(TEXT("%%"), TEXT("%"));
}

FBonusList FBonusList::Roll(int32 Count, int32 ItemLevel, bool bWeapon)
{
	TArray<int32> Free;
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Kinds); ++Index)
	{
		if (bWeapon ? Kinds[Index].bWeapon : Kinds[Index].bArmor)
		{
			Free.Add(Index);
		}
	}

	FBonusList Result;
	for (int32 Done = 0; Done < Count && !Free.IsEmpty(); ++Done)
	{
		const int32 Pick = FMath::RandHelper(Free.Num());
		const FBonusKind& Kind = Kinds[Free[Pick]];
		// nejlepsi hodnoty davaji jen veci z vyssich levelu
		const float Reach = FMath::Clamp(0.45f + 0.05f * ItemLevel, 0.0f, 1.0f);
		FItemBonus& Bonus = Result.List.AddDefaulted_GetRef();
		Bonus.Kind = static_cast<EItemBonus>(Free[Pick]);
		Bonus.Value = FMath::RoundToFloat(FMath::Lerp(Kind.Min, Kind.Max, FMath::FRand() * Reach));
		Free.RemoveAt(Pick);
	}
	return Result;
}

int32 FBonusList::RollCount(float Luck)
{
	const float Roll = FMath::FRand() / (1.0f + Luck * 0.01f);
	return Roll < 0.05f ? 3 : Roll < 0.2f ? 2 : Roll < 0.55f ? 1 : 0;
}

FLinearColor FBonusList::GetColor(int32 Count)
{
	const FLinearColor Colors[] = { FLinearColor(1.0f, 0.6f, 0.1f), FLinearColor(0.35f, 0.65f, 1.0f), FLinearColor(1.0f, 0.82f, 0.2f), FLinearColor(0.85f, 0.35f, 1.0f) };
	return Colors[FMath::Clamp(Count, 0, Most)];
}

FString FBonusList::GetRarity(int32 Count)
{
	const TCHAR* Names[] = { TEXT("Běžná věc"), TEXT("Kouzelná věc"), TEXT("Vzácná věc"), TEXT("Legendární věc") };
	return Tr(Names[FMath::Clamp(Count, 0, Most)]);
}
