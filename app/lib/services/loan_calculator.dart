import 'dart:math';
import '../models/models.dart';

/// Pure calculation matching ADR-0001: Deterministic Loan Amortization.
/// Computes monthly payment (EMI), total interest, and amortization schedule.
class LoanCalculator {
  static LoanCalculationResult calculateAmortization({
    required double principal,
    required double annualInterestRate,
    required int months,
  }) {
    if (principal <= 0) {
      throw ArgumentError('Số tiền vay (principal) phải lớn hơn 0.');
    }
    if (months <= 0) {
      throw ArgumentError('Thời hạn vay (months) phải lớn hơn 0.');
    }

    final double rateFraction;
    final double ratePercent;
    if (annualInterestRate > 0 && annualInterestRate <= 1) {
      rateFraction = annualInterestRate;
      ratePercent = annualInterestRate * 100;
    } else {
      ratePercent = annualInterestRate;
      rateFraction = annualInterestRate / 100;
    }

    final double monthlyRate = rateFraction / 12;
    final List<LoanScheduleItem> schedule = [];

    if (monthlyRate == 0) {
      final double basePayment = (principal / months).roundToDouble();
      double rem = principal;
      double totalPay = 0;

      for (int m = 1; m <= months; m++) {
        final double payment = (m == months) ? rem : basePayment;
        final double principalPart = payment;
        rem -= principalPart;
        if (rem < 0) rem = 0;
        totalPay += payment;

        schedule.add(
          LoanScheduleItem(
            month: m,
            payment: payment,
            principal: principalPart,
            interest: 0,
            remainingBalance: rem,
          ),
        );
      }

      return LoanCalculationResult(
        principal: principal,
        annualRatePercent: ratePercent,
        months: months,
        monthlyPayment: basePayment,
        totalPayment: totalPay,
        totalInterest: 0,
        schedule: schedule,
      );
    } else {
      // EMI formula: PMT = P * r * (1+r)^n / ((1+r)^n - 1)
      final double factor = pow(1 + monthlyRate, months).toDouble();
      final double rawMonthlyPayment = principal * monthlyRate * factor / (factor - 1);
      final double monthlyPayment = rawMonthlyPayment.roundToDouble();

      double rem = principal;
      double totalInterest = 0;
      double totalPayment = 0;

      for (int m = 1; m <= months; m++) {
        final double interestPart = (rem * monthlyRate).roundToDouble();
        double principalPart = monthlyPayment - interestPart;
        double payment = monthlyPayment;

        if (m == months || rem <= principalPart) {
          principalPart = rem;
          payment = principalPart + interestPart;
          rem = 0;
        } else {
          rem -= principalPart;
        }

        totalInterest += interestPart;
        totalPayment += payment;

        schedule.add(
          LoanScheduleItem(
            month: m,
            payment: payment,
            principal: principalPart,
            interest: interestPart,
            remainingBalance: rem < 0 ? 0 : rem,
          ),
        );
      }

      return LoanCalculationResult(
        principal: principal,
        annualRatePercent: ratePercent,
        months: months,
        monthlyPayment: monthlyPayment,
        totalPayment: totalPayment,
        totalInterest: totalInterest,
        schedule: schedule,
      );
    }
  }
}
