#include "Combat/StatsComponent.h"
#include "Combat/MetinHUD.h"
#include "Misc/AutomationTest.h"

void UStatsComponent::Refill()
{
	HP = MaxHP;
	MP = MaxMP;
}

float UStatsComponent::TakeHit(float RawDamage, const FVector& HitLocation)
{
	if (IsDead() || RawDamage <= 0.0f)
	{
		return 0.0f;
	}

	// zasah vzdy ubere aspon 1 HP, aby vysoka obrana neudelala nesmrtelneho nepritele
	const float Damage = FMath::Max(1.0f, FMath::RoundToFloat(RawDamage - Defense));
	HP = FMath::Max(0.0f, HP - Damage);

	AMetinHUD::ShowDamage(GetOwner(), HitLocation, Damage);

	return Damage;
}

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FStatsTakeHitTest, "Yamurath.Stats.TakeHit", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::EngineFilter)

bool FStatsTakeHitTest::RunTest(const FString& Parameters)
{
	UStatsComponent* Stats = NewObject<UStatsComponent>();
	Stats->MaxHP = 20.0f;
	Stats->Defense = 5.0f;
	Stats->Refill();

	TestEqual(TEXT("obrana snizi poskozeni"), Stats->TakeHit(15.0f, FVector::ZeroVector), 10.0f);
	TestEqual(TEXT("HP kleslo"), Stats->HP, 10.0f);
	TestEqual(TEXT("slaby zasah ubere aspon 1"), Stats->TakeHit(2.0f, FVector::ZeroVector), 1.0f);
	TestEqual(TEXT("nulovy zasah nic nedela"), Stats->TakeHit(0.0f, FVector::ZeroVector), 0.0f);
	Stats->TakeHit(999.0f, FVector::ZeroVector);
	TestEqual(TEXT("HP neklesne pod nulu"), Stats->HP, 0.0f);
	TestTrue(TEXT("je mrtvy"), Stats->IsDead());
	TestEqual(TEXT("mrtvy uz nedostane zasah"), Stats->TakeHit(50.0f, FVector::ZeroVector), 0.0f);
	return true;
}

#endif
